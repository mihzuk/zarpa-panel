"""Lógica de los comandos de configuración y las bienvenidas."""

import asyncio
import logging
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from zarpa import exceptions

from zarpa_panel import textos
from zarpa_panel.repositorio import Bienvenida, BienvenidaChat, Repositorio

ROLES_STAFF = frozenset({100, 101, 102})
# Segundos que se esperan para juntar en un mensaje a quienes entran a la vez: en una oleada de
# cuentas, un mensaje por cada una llenaría el chat y AltAmino podría limitar al bot.
ESPERA_AGRUPAR = 5.0
# Nombres que se escriben en una bienvenida agrupada; el resto solo se cuenta.
MAX_NOMBRES = 10
MAX_PLANTILLA = 1000
AQUI = frozenset({"aquí", "aqui"})

# AltAmino solo dibuja una mención como etiqueta (y avisa a la persona) si el nombre va entre
# estas marcas invisibles, como hace la app, y su ID viaja en mentionUserIds.
INICIO_MENCION = "‎‏"
FIN_MENCION = " ‌‬‭"

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class Respuesta:
    texto: str
    menciones: tuple[str, ...] = ()


def es_staff(autor: Any) -> bool:
    try:
        return int(autor.role or 0) in ROLES_STAFF
    except (TypeError, ValueError):
        return False


def mencion(nombre: str) -> str:
    return f"{INICIO_MENCION}@{nombre}{FIN_MENCION}"


def unir_nombres(nombres: list[str]) -> str:
    """["Ana", "Leo", "Sol"] -> "Ana, Leo y Sol"; con más de MAX_NOMBRES, cuenta el resto."""
    visibles = nombres[:MAX_NOMBRES]
    resto = len(nombres) - len(visibles)
    if resto:
        visibles.append(textos.OTROS.format(cantidad=resto))
    if len(visibles) == 1:
        return visibles[0]
    return f"{', '.join(visibles[:-1])} y {visibles[-1]}"


def personalizar(plantilla: str, llegados: list[tuple[str, str]]) -> Respuesta:
    """Rellena {usuario} con las menciones de quienes llegan y {id_usuario} con sus IDs."""
    visibles = llegados[:MAX_NOMBRES]
    nombres = [mencion(nombre) for nombre, _ in visibles]
    nombres += [""] * (len(llegados) - len(visibles))
    texto = plantilla.replace("{usuario}", unir_nombres(nombres)).replace(
        "{id_usuario}", ", ".join(user_id for _, user_id in llegados)
    )
    menciones = tuple(user_id for _, user_id in visibles) if "{usuario}" in plantilla else ()
    return Respuesta(texto, menciones)


def _texto_valido(texto: str) -> str | None:
    """None si el texto vale; si no, el aviso de por qué no."""
    if not texto.strip():
        return textos.TEXTO_VACIO
    if len(texto) > MAX_PLANTILLA:
        return textos.TEXTO_LARGO.format(maximo=MAX_PLANTILLA)
    return None


def procesar_comando(
    repositorio: Repositorio,
    com_id: str,
    chat_id: str,
    contenido: str,
    nombre: str,
    user_id: str,
) -> Respuesta:
    partes = contenido.strip().split(maxsplit=1)
    if not partes or partes[0].lower() != "bienvenida":
        return Respuesta(textos.AYUDA)
    resto = partes[1] if len(partes) > 1 else ""
    primera = resto.split(maxsplit=1)
    aqui = bool(primera) and primera[0].lower() in AQUI
    if aqui:
        resto = primera[1] if len(primera) > 1 else ""
    trozos = resto.split(maxsplit=1)
    accion = trozos[0].lower() if trozos else "ver"
    texto = trozos[1] if len(trozos) > 1 else ""
    if aqui:
        return _del_chat(repositorio, com_id, chat_id, accion, texto, nombre, user_id)
    return _de_la_comunidad(repositorio, com_id, accion, texto, nombre, user_id)


def _de_la_comunidad(
    repositorio: Repositorio, com_id: str, accion: str, texto: str, nombre: str, user_id: str
) -> Respuesta:
    bienvenida = repositorio.obtener_bienvenida(com_id)
    if accion == "ver":
        estado = textos.ESTADO_ACTIVA if bienvenida.activa else textos.ESTADO_APAGADA
        return Respuesta(f"{estado}\n{textos.MENSAJE_ACTUAL}\n{bienvenida.plantilla}")
    if accion in ("activar", "apagar"):
        activa = accion == "activar"
        repositorio.guardar_bienvenida(com_id, Bienvenida(activa, bienvenida.plantilla))
        return Respuesta(textos.BIENVENIDA_ACTIVADA if activa else textos.BIENVENIDA_APAGADA)
    if accion == "texto":
        if aviso := _texto_valido(texto):
            return Respuesta(aviso)
        repositorio.guardar_bienvenida(com_id, Bienvenida(bienvenida.activa, texto))
        return Respuesta(textos.TEXTO_GUARDADO)
    if accion == "probar":
        return _vista_previa(bienvenida.plantilla, nombre, user_id)
    return Respuesta(textos.AYUDA)


def _del_chat(
    repositorio: Repositorio,
    com_id: str,
    chat_id: str,
    accion: str,
    texto: str,
    nombre: str,
    user_id: str,
) -> Respuesta:
    propia = repositorio.obtener_bienvenida_chat(com_id, chat_id) or BienvenidaChat(None, None)
    if accion == "ver":
        vale = repositorio.bienvenida_de_chat(com_id, chat_id)
        estado = textos.ESTADO_ACTIVA if vale.activa else textos.ESTADO_APAGADA
        origen = (
            textos.CHAT_SIGUE_COMUNIDAD
            if propia == BienvenidaChat(None, None)
            else textos.CHAT_TIENE_LA_SUYA
        )
        return Respuesta(f"{estado}\n{origen}\n{textos.MENSAJE_ACTUAL}\n{vale.plantilla}")
    if accion in ("activar", "apagar"):
        activa = accion == "activar"
        repositorio.guardar_bienvenida_chat(com_id, chat_id, BienvenidaChat(activa, propia.plantilla))
        return Respuesta(textos.CHAT_ACTIVADA if activa else textos.CHAT_APAGADA)
    if accion == "texto":
        if aviso := _texto_valido(texto):
            return Respuesta(aviso)
        repositorio.guardar_bienvenida_chat(com_id, chat_id, BienvenidaChat(propia.activa, texto))
        return Respuesta(textos.CHAT_TEXTO_GUARDADO)
    if accion == "quitar":
        repositorio.quitar_bienvenida_chat(com_id, chat_id)
        return Respuesta(textos.CHAT_QUITADA)
    if accion == "probar":
        vale = repositorio.bienvenida_de_chat(com_id, chat_id)
        return _vista_previa(vale.plantilla, nombre, user_id)
    return Respuesta(textos.AYUDA)


def _vista_previa(plantilla: str, nombre: str, user_id: str) -> Respuesta:
    previa = personalizar(plantilla, [(nombre, user_id)])
    return Respuesta(f"{textos.PREVIA}\n{previa.texto}", previa.menciones)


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
            respuesta = Respuesta(textos.SOLO_STAFF)
        else:
            contenido = str(event.message.content or "")
            partes = contenido.strip().split(maxsplit=1)
            if partes and partes[0].lower() == "prueba":
                respuesta = Respuesta(
                    await self._probar(event, partes[1] if len(partes) > 1 else "")
                )
            else:
                respuesta = procesar_comando(
                    self.repositorio,
                    str(event.comId),
                    str(event.message.chatId),
                    contenido,
                    str(autor.nickname or "amigo"),
                    str(autor.userId),
                )
        await event.sub_client.send_message(
            event.message.chatId,
            respuesta.texto,
            mentionUserIds=list(respuesta.menciones) or None,
        )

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
        clave = (str(event.comId), str(event.message.chatId))
        if not self.repositorio.bienvenida_de_chat(*clave).activa:
            return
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
        bienvenida = self.repositorio.bienvenida_de_chat(*clave)
        if not bienvenida.activa:
            return
        mensaje = personalizar(bienvenida.plantilla, llegados)
        try:
            await sub_client.send_message(
                clave[1], mensaje.texto, mentionUserIds=list(mensaje.menciones) or None
            )
        except (exceptions.AminoError, exceptions.LibraryError) as error:
            log.warning("No pude dar la bienvenida en %s: %s", clave[1], type(error).__name__)

    async def esperar_bienvenidas(self) -> None:
        """Espera a que salgan las bienvenidas pendientes."""
        while self._tareas:
            await asyncio.gather(*self._tareas)
