"""Lógica de los comandos de configuración y las bienvenidas."""

from collections.abc import Callable
from typing import Any

from zarpa import exceptions

from zarpa_panel import textos
from zarpa_panel.repositorio import Bienvenida, Repositorio

ROLES_STAFF = frozenset({100, 101, 102})


def es_staff(autor: Any) -> bool:
    try:
        return int(autor.role or 0) in ROLES_STAFF
    except (TypeError, ValueError):
        return False


def personalizar(plantilla: str, nombre: str, user_id: str) -> str:
    return plantilla.replace("{usuario}", nombre).replace("{id_usuario}", user_id)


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
        return f"{estado}\nMensaje: {bienvenida.plantilla}"
    if accion == "activar":
        repositorio.guardar_bienvenida(com_id, Bienvenida(True, bienvenida.plantilla))
        return textos.BIENVENIDA_ACTIVADA
    if accion == "apagar":
        repositorio.guardar_bienvenida(com_id, Bienvenida(False, bienvenida.plantilla))
        return textos.BIENVENIDA_APAGADA
    if accion == "texto":
        if len(partes) < 3 or not partes[2].strip():
            return textos.TEXTO_VACIO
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
    ):
        self.repositorio = repositorio
        self.id_del_bot = id_del_bot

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
        autor = event.message.author
        if self._es_el_bot(autor.userId):
            return
        bienvenida = self.repositorio.obtener_bienvenida(str(event.comId))
        if not bienvenida.activa:
            return
        mensaje = personalizar(
            bienvenida.plantilla,
            str(autor.nickname or "amigo"),
            str(autor.userId),
        )
        await event.sub_client.send_message(event.message.chatId, mensaje)
