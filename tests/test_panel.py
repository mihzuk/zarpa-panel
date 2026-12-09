import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from zarpa import exceptions

from zarpa_panel import textos
from zarpa_panel.panel import (
    MAX_NOMBRES,
    MAX_PLANTILLA,
    Panel,
    es_staff,
    mencion,
    personalizar,
    unir_nombres,
)
from zarpa_panel.repositorio import Bienvenida, BienvenidaChat, Repositorio


class SubClienteFalso:
    def __init__(self) -> None:
        self.mensajes: list[tuple[str, str]] = []
        self.menciones: list[list[str] | None] = []
        self.perfiles_consultados: list[str] = []
        self.chats_consultados: list[str] = []
        self.error_prueba: Exception | None = None
        self.perfil = SimpleNamespace(nickname="Luna")
        self.chat = SimpleNamespace(title="Chat de pruebas", membersCount=8)

    async def send_message(
        self, chat_id: str, contenido: str, mentionUserIds: list[str] | None = None
    ) -> None:
        self.mensajes.append((chat_id, contenido))
        self.menciones.append(mentionUserIds)

    async def get_user_info(self, user_id: str) -> Any:
        self.perfiles_consultados.append(user_id)
        if self.error_prueba is not None:
            raise self.error_prueba
        return self.perfil

    async def get_chat(self, chat_id: str) -> Any:
        self.chats_consultados.append(chat_id)
        if self.error_prueba is not None:
            raise self.error_prueba
        return self.chat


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
        self.panel = Panel(self.repositorio, lambda: "bot-1", espera_agrupar=0)

    def test_roles_staff_y_roles_invalidos(self) -> None:
        for rol in (100, 101, 102, "100"):
            with self.subTest(rol=rol):
                self.assertTrue(es_staff(SimpleNamespace(role=rol)))
        roles_invalidos: tuple[Any, ...] = (0, "desconocido", object())
        for rol in roles_invalidos:
            with self.subTest(rol=rol):
                self.assertFalse(es_staff(SimpleNamespace(role=rol)))

    async def test_staff_puede_probar_su_perfil_sin_aceptar_ids(self) -> None:
        event = crear_evento(contenido="prueba perfil")
        await self.panel.manejar_comando(event)
        self.assertEqual(event.sub_client.perfiles_consultados, ["usuario-1"])
        self.assertEqual(event.sub_client.chats_consultados, [])
        self.assertEqual(event.sub_client.mensajes[-1][1], "[C]Prueba de perfil correcta: Luna.")

        event.message.content = "prueba perfil otro-usuario"
        await self.panel.manejar_comando(event)
        self.assertEqual(event.sub_client.perfiles_consultados, ["usuario-1"])
        self.assertEqual(event.sub_client.mensajes[-1][1], textos.PRUEBAS_AYUDA)

    async def test_staff_puede_probar_solo_el_chat_actual(self) -> None:
        event = crear_evento(contenido="prueba chat", chat_id="chat-actual")
        await self.panel.manejar_comando(event)
        self.assertEqual(event.sub_client.chats_consultados, ["chat-actual"])
        self.assertEqual(event.sub_client.perfiles_consultados, [])
        self.assertEqual(
            event.sub_client.mensajes[-1][1],
            "[C]Prueba del chat correcta: Chat de pruebas (8 miembros).",
        )

    async def test_pruebas_muestran_respaldo_si_la_api_no_devuelve_datos(self) -> None:
        event = crear_evento(contenido="prueba perfil")
        event.sub_client.perfil = SimpleNamespace(nickname=None)
        await self.panel.manejar_comando(event)
        self.assertEqual(event.sub_client.mensajes[-1][1], "[C]Prueba de perfil correcta: sin nombre.")

        event.message.content = "prueba chat"
        event.sub_client.chat = SimpleNamespace(title=None, membersCount=None)
        await self.panel.manejar_comando(event)
        self.assertEqual(
            event.sub_client.mensajes[-1][1],
            "[C]Prueba del chat correcta: sin título (cantidad de miembros desconocida).",
        )

    async def test_pruebas_desconocidas_o_incompletas_muestran_ayuda(self) -> None:
        for contenido in ("prueba", "prueba borrar"):
            with self.subTest(contenido=contenido):
                event = crear_evento(contenido=contenido)
                await self.panel.manejar_comando(event)
                self.assertEqual(event.sub_client.mensajes[-1][1], textos.PRUEBAS_AYUDA)
                self.assertEqual(event.sub_client.perfiles_consultados, [])
                self.assertEqual(event.sub_client.chats_consultados, [])

    async def test_no_staff_no_puede_ejecutar_pruebas_de_lectura(self) -> None:
        event = crear_evento(rol=0, contenido="prueba perfil")
        await self.panel.manejar_comando(event)
        self.assertEqual(event.sub_client.mensajes[-1][1], textos.SOLO_STAFF)
        self.assertEqual(event.sub_client.perfiles_consultados, [])
        self.assertEqual(event.sub_client.chats_consultados, [])

    async def test_error_de_zarpa_se_informa_sin_ocultar_la_prueba_fallida(self) -> None:
        event = crear_evento(contenido="prueba perfil")
        event.sub_client.error_prueba = exceptions.ConnectionFailed("sin conexión")
        await self.panel.manejar_comando(event)
        self.assertEqual(
            event.sub_client.mensajes[-1][1],
            "[CI]Falló la prueba de perfil: ConnectionFailed.",
        )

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
            f"{textos.PREVIA}\n¡Hola {mencion('Luna')}, tu ID es usuario-1!",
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

        event.message.content = "bienvenida desconocida"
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
        await self.panel.esperar_bienvenidas()
        self.assertEqual(event.sub_client.mensajes, [("chat-1", f"¡Hola, {mencion('Luna')}!")])
        self.assertEqual(event.sub_client.menciones, [["usuario-1"]])

        otra_comunidad = crear_evento(com_id=150, contenido=None)
        await self.panel.dar_bienvenida(otra_comunidad)
        await self.panel.esperar_bienvenidas()
        self.assertEqual(otra_comunidad.sub_client.mensajes, [])

    async def test_bienvenida_desactivada_y_eventos_del_bot_no_envian(self) -> None:
        event = crear_evento(contenido=None)
        await self.panel.dar_bienvenida(event)
        await self.panel.esperar_bienvenidas()
        self.assertEqual(event.sub_client.mensajes, [])

        evento_bot = crear_evento(user_id="bot-1", contenido="bienvenida activar")
        await self.panel.manejar_comando(evento_bot)
        await self.panel.dar_bienvenida(evento_bot)
        await self.panel.esperar_bienvenidas()
        self.assertEqual(evento_bot.sub_client.mensajes, [])
        self.assertFalse(self.repositorio.obtener_bienvenida("302").activa)

    async def test_mensaje_configurado_y_vista_previa_no_activa_la_bienvenida(self) -> None:
        event = crear_evento(contenido="bienvenida texto Hola {usuario}")
        await self.panel.manejar_comando(event)
        event.message.content = "bienvenida probar"
        await self.panel.manejar_comando(event)
        self.assertEqual(event.sub_client.mensajes[-1][1], f"{textos.PREVIA}\nHola {mencion('Luna')}")
        self.assertFalse(self.repositorio.obtener_bienvenida("302").activa)

    async def test_ver_ensena_estado_y_mensaje(self) -> None:
        self.repositorio.guardar_bienvenida("302", Bienvenida(True, "Hola {usuario}"))
        event = crear_evento(contenido="bienvenida ver")
        await self.panel.manejar_comando(event)
        self.assertEqual(
            event.sub_client.mensajes[-1][1],
            f"{textos.ESTADO_ACTIVA}\n{textos.MENSAJE_ACTUAL}\nHola {{usuario}}",
        )

    async def test_texto_demasiado_largo_no_se_guarda(self) -> None:
        event = crear_evento(contenido="bienvenida texto " + "a" * (MAX_PLANTILLA + 1))
        await self.panel.manejar_comando(event)
        self.assertEqual(
            event.sub_client.mensajes[-1][1],
            textos.TEXTO_LARGO.format(maximo=MAX_PLANTILLA),
        )
        self.assertEqual(self.repositorio.obtener_bienvenida("302").plantilla, textos.PLANTILLA_INICIAL)

    def test_unir_nombres(self) -> None:
        self.assertEqual(unir_nombres(["Ana"]), "Ana")
        self.assertEqual(unir_nombres(["Ana", "Leo"]), "Ana y Leo")
        self.assertEqual(unir_nombres(["Ana", "Leo", "Sol"]), "Ana, Leo y Sol")
        muchos = [f"n{numero}" for numero in range(MAX_NOMBRES + 3)]
        self.assertTrue(unir_nombres(muchos).endswith("n9 y 3 más"))

    async def test_quienes_entran_a_la_vez_reciben_un_solo_mensaje(self) -> None:
        self.repositorio.guardar_bienvenida("302", Bienvenida(True, "¡Hola, {usuario}! ({id_usuario})"))
        sub_client = SubClienteFalso()
        for nombre in ("Ana", "Leo", "Sol"):
            event = crear_evento(contenido=None, nombre=nombre, user_id=f"id-{nombre}")
            event.sub_client = sub_client
            await self.panel.dar_bienvenida(event)
        otro_chat = crear_evento(contenido=None, chat_id="chat-2", nombre="Eva")
        otro_chat.sub_client = sub_client
        await self.panel.dar_bienvenida(otro_chat)
        await self.panel.esperar_bienvenidas()
        self.assertEqual(
            sub_client.mensajes,
            [
                (
                    "chat-1",
                    f"¡Hola, {mencion('Ana')}, {mencion('Leo')} y {mencion('Sol')}! "
                    "(id-Ana, id-Leo, id-Sol)",
                ),
                ("chat-2", f"¡Hola, {mencion('Eva')}! (usuario-1)"),
            ],
        )
        # Pasada la espera, quien entra después recibe su propio mensaje.
        event = crear_evento(contenido=None, nombre="Bea")
        event.sub_client = sub_client
        await self.panel.dar_bienvenida(event)
        await self.panel.esperar_bienvenidas()
        self.assertEqual(sub_client.mensajes[-1], ("chat-1", f"¡Hola, {mencion('Bea')}! (usuario-1)"))
        self.assertEqual(sub_client.menciones[0], ["id-Ana", "id-Leo", "id-Sol"])

    async def test_si_se_apaga_durante_la_espera_no_se_envia(self) -> None:
        self.repositorio.guardar_bienvenida("302", Bienvenida(True, "Hola"))
        event = crear_evento(contenido=None)
        await self.panel.dar_bienvenida(event)
        self.repositorio.guardar_bienvenida("302", Bienvenida(False, "Hola"))
        await self.panel.esperar_bienvenidas()
        self.assertEqual(event.sub_client.mensajes, [])

    async def test_un_fallo_al_enviar_la_bienvenida_se_registra(self) -> None:
        self.repositorio.guardar_bienvenida("302", Bienvenida(True, "Hola"))
        event = crear_evento(contenido=None)

        async def fallar(chat_id: str, contenido: str, mentionUserIds: object = None) -> None:
            raise exceptions.ConnectionFailed("sin conexión")

        event.sub_client.send_message = fallar
        await self.panel.dar_bienvenida(event)
        with self.assertLogs("zarpa_panel.panel", "WARNING") as registro:
            await self.panel.esperar_bienvenidas()
        self.assertIn("ConnectionFailed", registro.output[0])


    def test_personalizar_menciona_solo_si_la_plantilla_lo_pide(self) -> None:
        self.assertEqual(personalizar("Hola", [("Ana", "1")]).menciones, ())
        muchos = [(f"n{numero}", str(numero)) for numero in range(MAX_NOMBRES + 2)]
        respuesta = personalizar("{usuario}", muchos)
        self.assertEqual(len(respuesta.menciones), MAX_NOMBRES)
        self.assertTrue(respuesta.texto.endswith("y 2 más"))

    async def test_bienvenida_propia_de_un_chat(self) -> None:
        self.repositorio.guardar_bienvenida("302", Bienvenida(True, "Hola {usuario}"))
        event = crear_evento(contenido="bienvenida aquí texto Hola a este chat, {usuario}")
        await self.panel.manejar_comando(event)
        self.assertEqual(event.sub_client.mensajes[-1][1], textos.CHAT_TEXTO_GUARDADO)
        # Lo demás sigue siendo de la comunidad: estaba activa, sigue activa.
        self.assertEqual(
            self.repositorio.bienvenida_de_chat("302", "chat-1"),
            Bienvenida(True, "Hola a este chat, {usuario}"),
        )
        self.assertEqual(
            self.repositorio.bienvenida_de_chat("302", "chat-2"), Bienvenida(True, "Hola {usuario}")
        )

        event.message.content = "bienvenida aqui ver"
        await self.panel.manejar_comando(event)
        self.assertIn(textos.CHAT_TIENE_LA_SUYA, event.sub_client.mensajes[-1][1])
        self.assertIn("Hola a este chat", event.sub_client.mensajes[-1][1])

        event.message.content = "bienvenida aquí probar"
        await self.panel.manejar_comando(event)
        self.assertIn(f"Hola a este chat, {mencion('Luna')}", event.sub_client.mensajes[-1][1])
        self.assertEqual(event.sub_client.menciones[-1], ["usuario-1"])

        event.message.content = "bienvenida aquí apagar"
        await self.panel.manejar_comando(event)
        self.assertEqual(event.sub_client.mensajes[-1][1], textos.CHAT_APAGADA)
        llegada = crear_evento(contenido=None, user_id="nuevo")
        await self.panel.dar_bienvenida(llegada)
        otro_chat = crear_evento(contenido=None, user_id="nuevo", chat_id="chat-2")
        await self.panel.dar_bienvenida(otro_chat)
        await self.panel.esperar_bienvenidas()
        self.assertEqual(llegada.sub_client.mensajes, [])
        self.assertEqual(len(otro_chat.sub_client.mensajes), 1)

        event.message.content = "bienvenida aquí quitar"
        await self.panel.manejar_comando(event)
        self.assertEqual(event.sub_client.mensajes[-1][1], textos.CHAT_QUITADA)
        self.assertIsNone(self.repositorio.obtener_bienvenida_chat("302", "chat-1"))

        event.message.content = "bienvenida aquí"
        await self.panel.manejar_comando(event)
        self.assertIn(textos.CHAT_SIGUE_COMUNIDAD, event.sub_client.mensajes[-1][1])

    async def test_un_chat_puede_activarla_aunque_la_comunidad_no(self) -> None:
        event = crear_evento(contenido="bienvenida aquí activar")
        await self.panel.manejar_comando(event)
        self.assertEqual(event.sub_client.mensajes[-1][1], textos.CHAT_ACTIVADA)
        self.assertEqual(
            self.repositorio.obtener_bienvenida_chat("302", "chat-1"), BienvenidaChat(True, None)
        )
        self.assertTrue(self.repositorio.bienvenida_de_chat("302", "chat-1").activa)
        self.assertFalse(self.repositorio.bienvenida_de_chat("302", "chat-2").activa)

    async def test_comandos_del_chat_incompletos(self) -> None:
        for contenido, esperado in (
            ("bienvenida aquí texto", textos.TEXTO_VACIO),
            ("bienvenida aquí borrar", textos.AYUDA),
            (
                "bienvenida aquí texto " + "a" * (MAX_PLANTILLA + 1),
                textos.TEXTO_LARGO.format(maximo=MAX_PLANTILLA),
            ),
        ):
            with self.subTest(contenido=contenido[:30]):
                event = crear_evento(contenido=contenido)
                await self.panel.manejar_comando(event)
                self.assertEqual(event.sub_client.mensajes[-1][1], esperado)
        self.assertIsNone(self.repositorio.obtener_bienvenida_chat("302", "chat-1"))


if __name__ == "__main__":
    unittest.main()
