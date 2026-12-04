import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from zarpa_panel import textos
from zarpa_panel.panel import Panel, es_staff
from zarpa_panel.repositorio import Bienvenida, Repositorio


class SubClienteFalso:
    def __init__(self) -> None:
        self.mensajes: list[tuple[str, str]] = []

    async def send_message(self, chat_id: str, contenido: str) -> None:
        self.mensajes.append((chat_id, contenido))


def crear_evento(
    *,
    rol: Any = 100,
    contenido: str | None = "",
    user_id: str = "usuario-1",
    nombre: str = "Luna",
    com_id: int = 302,
    chat_id: str = "chat-1",
) -> SimpleNamespace:
    autor = SimpleNamespace(userId=user_id, nickname=nombre, role=rol)
    mensaje = SimpleNamespace(author=autor, content=contenido, chatId=chat_id)
    return SimpleNamespace(message=mensaje, comId=com_id, sub_client=SubClienteFalso())


class PruebasPanel(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        temporal = tempfile.TemporaryDirectory()
        self.addCleanup(temporal.cleanup)
        self.repositorio = Repositorio(Path(temporal.name) / "panel.sqlite3")
        self.panel = Panel(self.repositorio, lambda: "bot-1")

    def test_roles_staff_y_roles_invalidos(self) -> None:
        for rol in (100, 101, 102, "100"):
            with self.subTest(rol=rol):
                self.assertTrue(es_staff(SimpleNamespace(role=rol)))
        roles_invalidos: tuple[Any, ...] = (0, "desconocido", object())
        for rol in roles_invalidos:
            with self.subTest(rol=rol):
                self.assertFalse(es_staff(SimpleNamespace(role=rol)))

    def test_configuracion_por_comunidad_persiste(self) -> None:
        inicial = self.repositorio.obtener_bienvenida("302")
        self.assertFalse(inicial.activa)
        self.assertEqual(inicial.plantilla, textos.PLANTILLA_INICIAL)
        self.repositorio.guardar_bienvenida("302", Bienvenida(True, "Hola {usuario}"))
        self.assertEqual(self.repositorio.obtener_bienvenida("302"), Bienvenida(True, "Hola {usuario}"))
        self.assertNotEqual(
            self.repositorio.obtener_bienvenida("150"),
            self.repositorio.obtener_bienvenida("302"),
        )

    async def test_no_staff_no_puede_cambiar_ajustes(self) -> None:
        event = crear_evento(rol=0, contenido="bienvenida activar")
        await self.panel.manejar_comando(event)
        self.assertFalse(self.repositorio.obtener_bienvenida("302").activa)
        self.assertEqual(event.sub_client.mensajes, [("chat-1", textos.SOLO_STAFF)])

    async def test_staff_configura_estado_texto_y_vista_previa(self) -> None:
        event = crear_evento(contenido="bienvenida texto ¡Hola {usuario}, tu ID es {id_usuario}!")
        await self.panel.manejar_comando(event)
        self.assertEqual(event.sub_client.mensajes[-1][1], textos.TEXTO_GUARDADO)

        event.message.content = "bienvenida activar"
        await self.panel.manejar_comando(event)
        self.assertEqual(event.sub_client.mensajes[-1][1], textos.BIENVENIDA_ACTIVADA)

        event.message.content = "bienvenida probar"
        await self.panel.manejar_comando(event)
        self.assertEqual(
            event.sub_client.mensajes[-1][1],
            f"{textos.PREVIA}\n¡Hola Luna, tu ID es usuario-1!",
        )
        self.assertTrue(self.repositorio.obtener_bienvenida("302").activa)

    async def test_estado_y_comandos_incompletos(self) -> None:
        event = crear_evento(contenido="bienvenida")
        await self.panel.manejar_comando(event)
        self.assertIn(textos.ESTADO_APAGADA, event.sub_client.mensajes[-1][1])

        event.message.content = "bienvenida texto   "
        await self.panel.manejar_comando(event)
        self.assertEqual(event.sub_client.mensajes[-1][1], textos.TEXTO_VACIO)

        event.message.content = "otra opcion"
        await self.panel.manejar_comando(event)
        self.assertEqual(event.sub_client.mensajes[-1][1], textos.AYUDA)

    async def test_desactivar_y_activar_no_pierde_plantilla(self) -> None:
        self.repositorio.guardar_bienvenida("302", Bienvenida(True, "¡Hola!"))
        event = crear_evento(contenido="bienvenida apagar", rol=101)
        await self.panel.manejar_comando(event)
        self.assertEqual(self.repositorio.obtener_bienvenida("302"), Bienvenida(False, "¡Hola!"))

        event.message.content = "bienvenida activar"
        event.message.author.role = 102
        await self.panel.manejar_comando(event)
        self.assertEqual(self.repositorio.obtener_bienvenida("302"), Bienvenida(True, "¡Hola!"))

    async def test_bienvenida_solo_se_envia_activa_en_su_comunidad(self) -> None:
        self.repositorio.guardar_bienvenida("302", Bienvenida(True, "¡Hola, {usuario}!"))
        event = crear_evento(contenido=None)
        await self.panel.dar_bienvenida(event)
        self.assertEqual(event.sub_client.mensajes, [("chat-1", "¡Hola, Luna!")])

        otra_comunidad = crear_evento(com_id=150, contenido=None)
        await self.panel.dar_bienvenida(otra_comunidad)
        self.assertEqual(otra_comunidad.sub_client.mensajes, [])

    async def test_bienvenida_desactivada_y_eventos_del_bot_no_envian(self) -> None:
        event = crear_evento(contenido=None)
        await self.panel.dar_bienvenida(event)
        self.assertEqual(event.sub_client.mensajes, [])

        evento_bot = crear_evento(user_id="bot-1", contenido="bienvenida activar")
        await self.panel.manejar_comando(evento_bot)
        await self.panel.dar_bienvenida(evento_bot)
        self.assertEqual(evento_bot.sub_client.mensajes, [])
        self.assertFalse(self.repositorio.obtener_bienvenida("302").activa)

    async def test_mensaje_configurado_y_vista_previa_no_activa_la_bienvenida(self) -> None:
        event = crear_evento(contenido="bienvenida texto Hola {usuario}")
        await self.panel.manejar_comando(event)
        event.message.content = "bienvenida probar"
        await self.panel.manejar_comando(event)
        self.assertEqual(event.sub_client.mensajes[-1][1], f"{textos.PREVIA}\nHola Luna")
        self.assertFalse(self.repositorio.obtener_bienvenida("302").activa)


if __name__ == "__main__":
    unittest.main()
