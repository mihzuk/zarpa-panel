"""Lógica de los comandos de configuración y las bienvenidas."""

import asyncio
import logging
from collections.abc import Callable
from typing import Any

from zarpa import exceptions

from zarpa_panel import textos
from zarpa_panel.repositorio import Bienvenida, Repositorio

ROLES_STAFF = frozenset({100, 101, 102})
# Segundos que se esperan para juntar en un mensaje a quienes entran a la vez: en una oleada de
# cuentas, un mensaje por cada una llenaría el chat y AltAmino podría limitar al bot.
ESPERA_AGRUPAR = 5.0
# Nombres que se escriben en una bienvenida agrupada; el resto solo se cuenta.
MAX_NOMBRES = 10
MAX_PLANTILLA = 1000

log = logging.getLogger(__name__)


def es_staff(autor: Any) -> bool:
    try:
        return int(autor.role or 0) in ROLES_STAFF
    except (TypeError, ValueError):
        return False


def personalizar(plantilla: str, nombre: str, user_id: str) -> str:
    return plantilla.replace("{usuario}", nombre).replace("{id_usuario}", user_id)


def unir_nombres(nombres: list[str]) -> str:
    """["Ana", "Leo", "Sol"] -> "Ana, Leo y Sol"; con más de MAX_NOMBRES, cuenta el resto."""
    visibles = nombres[:MAX_NOMBRES]
    resto = len(nombres) - len(visibles)
    if resto:
        visibles.append(textos.OTROS.format(cantidad=resto))
    if len(visibles) == 1:
        return visibles[0]
    return f"{', '.join(visibles[:-1])} y {visibles[-1]}"


def procesar_comando(
    repositorio: Repositorio,
    com_id: str,
    contenido: str,
    nombre: str,
    user_id: str,
) -> str:
    partes = contenido.strip().split(maxsplit=2)
    if not partes or partes[0].lower() != "bienvenida":
        return textos.AYUDA

    accion = partes[1].lower() if len(partes) > 1 else "ver"
    bienvenida = repositorio.obtener_bienvenida(com_id)

    if accion == "ver":
        estado = textos.ESTADO_ACTIVA if bienvenida.activa else textos.ESTADO_APAGADA
        return f"{estado}\n{textos.MENSAJE_ACTUAL}\n{bienvenida.plantilla}"
    if accion == "activar":
        repositorio.guardar_bienvenida(com_id, Bienvenida(True, bienvenida.plantilla))
        return textos.BIENVENIDA_ACTIVADA
    if accion == "apagar":
        repositorio.guardar_bienvenida(com_id, Bienvenida(False, bienvenida.plantilla))
        return textos.BIENVENIDA_APAGADA
    if accion == "texto":
        if len(partes) < 3 or not partes[2].strip():
            return textos.TEXTO_VACIO
        if len(partes[2]) > MAX_PLANTILLA:
            return textos.TEXTO_LARGO.format(maximo=MAX_PLANTILLA)
        repositorio.guardar_bienvenida(com_id, Bienvenida(bienvenida.activa, partes[2]))
        return textos.TEXTO_GUARDADO
    if accion == "probar":
        return f"{textos.PREVIA}\n{personalizar(bienvenida.plantilla, nombre, user_id)}"
    return textos.AYUDA


class Panel:
    def __init__(
        self,
        repositorio: Repositorio,
        id_del_bot: Callable[[], str | None],
        espera_agrupar: float = ESPERA_AGRUPAR,
    ):
        self.repositorio = repositorio
        self.id_del_bot = id_del_bot
        self.espera_agrupar = espera_agrupar
        # (comunidad, chat) -> quienes esperan su bienvenida, como (nombre, id).
        self._pendientes: dict[tuple[str, str], list[tuple[str, str]]] = {}
        self._tareas: set[asyncio.Task[None]] = set()

    def _es_el_bot(self, user_id: object) -> bool:
        bot_id = self.id_del_bot()
        return bot_id is not None and str(user_id) == bot_id

    async def manejar_comando(self, event: Any) -> None:
        autor = event.message.author
        if self._es_el_bot(autor.userId):
            return
        if not es_staff(autor):
            respuesta = textos.SOLO_STAFF
        else:
            contenido = str(event.message.content or "")
            partes = contenido.strip().split(maxsplit=1)
            if partes and partes[0].lower() == "prueba":
                respuesta = await self._probar(event, partes[1] if len(partes) > 1 else "")
            else:
                respuesta = procesar_comando(
                    self.repositorio,
                    str(event.comId),
                    contenido,
                    str(autor.nickname or "amigo"),
                    str(autor.userId),
                )
        await event.sub_client.send_message(event.message.chatId, respuesta)

    async def _probar(self, event: Any, argumento: str) -> str:
        partes = argumento.split()
        if len(partes) != 1:
            return textos.PRUEBAS_AYUDA

        prueba = partes[0].lower()
        try:
            if prueba == "perfil":
                perfil = await event.sub_client.get_user_info(str(event.message.author.userId))
                return textos.PRUEBA_PERFIL_OK.format(nombre=perfil.nickname or "sin nombre")
            if prueba == "chat":
                chat = await event.sub_client.get_chat(str(event.message.chatId))
                titulo = chat.title or "sin título"
                miembros = (
                    f"{chat.membersCount} miembros"
                    if chat.membersCount is not None
                    else "cantidad de miembros desconocida"
                )
                return textos.PRUEBA_CHAT_OK.format(titulo=titulo, miembros=miembros)
        except (exceptions.AminoError, exceptions.LibraryError) as error:
            return textos.PRUEBA_FALLIDA.format(prueba=prueba, error=type(error).__name__)
        return textos.PRUEBAS_AYUDA

    async def dar_bienvenida(self, event: Any) -> None:
        """Apunta a quien entra y, si es el primero de su chat, programa la bienvenida.

        No espera aquí: Zarpa atiende los eventos uno detrás de otro y una pausa dentro del
        manejador frenaría a todos los demás.
        """
        autor = event.message.author
        if self._es_el_bot(autor.userId):
            return
        com_id = str(event.comId)
        if not self.repositorio.obtener_bienvenida(com_id).activa:
            return
        clave = (com_id, str(event.message.chatId))
        llegado = (str(autor.nickname or "amigo"), str(autor.userId))
        if clave in self._pendientes:
            self._pendientes[clave].append(llegado)
            return
        self._pendientes[clave] = [llegado]
        tarea = asyncio.create_task(self._enviar_bienvenida(clave, event.sub_client))
        self._tareas.add(tarea)
        tarea.add_done_callback(self._tareas.discard)

    async def _enviar_bienvenida(self, clave: tuple[str, str], sub_client: Any) -> None:
        await asyncio.sleep(self.espera_agrupar)
        llegados = self._pendientes.pop(clave)
        # Se vuelve a leer: el staff pudo apagarla o cambiar el texto durante la espera.
        bienvenida = self.repositorio.obtener_bienvenida(clave[0])
        if not bienvenida.activa:
            return
        mensaje = personalizar(
            bienvenida.plantilla,
            unir_nombres([nombre for nombre, _ in llegados]),
            ", ".join(user_id for _, user_id in llegados),
        )
        try:
            await sub_client.send_message(clave[1], mensaje)
        except (exceptions.AminoError, exceptions.LibraryError) as error:
            log.warning("No pude dar la bienvenida en %s: %s", clave[1], type(error).__name__)

    async def esperar_bienvenidas(self) -> None:
        """Espera a que salgan las bienvenidas pendientes."""
        while self._tareas:
            await asyncio.gather(*self._tareas)
