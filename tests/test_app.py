import tempfile
import unittest
from collections.abc import Callable
from pathlib import Path
from typing import Any, TypeVar

from zarpa.objects.args import wsEvent

from zarpa_panel.app import registrar_eventos
from zarpa_panel.panel import Panel
from zarpa_panel.repositorio import Repositorio

F = TypeVar("F", bound=Callable[..., Any])


class ClienteFalso:
    def __init__(self) -> None:
        self.comandos: dict[str, Callable[..., Any]] = {}
        self.eventos: dict[str | int, Callable[..., Any]] = {}

    def command(self, comandos: list[str]) -> Callable[[F], F]:
        def registrar(funcion: F) -> F:
            for comando in comandos:
                self.comandos[comando] = funcion
            return funcion

        return registrar

    def event(self, nombre: str | int) -> Callable[[F], F]:
        def registrar(funcion: F) -> F:
            self.eventos[nombre] = funcion
            return funcion

        return registrar


class ManejadorPanelFalso:
    def __init__(self) -> None:
        self.comandos: list[Any] = []
        self.bienvenidas: list[Any] = []

    async def manejar_comando(self, event: Any) -> None:
        self.comandos.append(event)

    async def dar_bienvenida(self, event: Any) -> None:
        self.bienvenidas.append(event)


class PruebasRegistroEventos(unittest.IsolatedAsyncioTestCase):
    def test_registra_comando_y_evento_de_entrada(self) -> None:
        with tempfile.TemporaryDirectory() as temporal:
            repositorio = Repositorio(Path(temporal) / "panel.sqlite3")
            cliente = ClienteFalso()
            registrar_eventos(cliente, Panel(repositorio, lambda: None))

        self.assertIn("!panel", cliente.comandos)
        self.assertIn(wsEvent.on_group_member_join, cliente.eventos)

    async def test_despacha_comando_y_evento_de_entrada_al_panel(self) -> None:
        cliente = ClienteFalso()
        panel = ManejadorPanelFalso()
        registrar_eventos(cliente, panel)
        evento = object()

        await cliente.comandos["!panel"](evento)
        await cliente.eventos[wsEvent.on_group_member_join](evento)

        self.assertEqual(panel.comandos, [evento])
        self.assertEqual(panel.bienvenidas, [evento])
