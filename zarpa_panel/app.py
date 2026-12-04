"""Registro de los eventos de Zarpa."""

from collections.abc import Callable
from typing import Any, Protocol, TypeVar

from zarpa.objects.args import wsEvent

F = TypeVar("F", bound=Callable[..., Any])


class ManejadorPanel(Protocol):
    async def manejar_comando(self, event: Any) -> None: ...

    async def dar_bienvenida(self, event: Any) -> None: ...


class ClienteEventos(Protocol):
    def command(self, comandos: list[str]) -> Callable[[F], F]: ...

    def event(self, tipo: str | int) -> Callable[[F], F]: ...


def registrar_eventos(cliente: ClienteEventos, panel: ManejadorPanel) -> None:
    @cliente.command(["!panel"])
    async def comando_panel(event: Any) -> None:
        await panel.manejar_comando(event)

    @cliente.event(wsEvent.on_group_member_join)
    async def al_entrar_a_un_chat(event: Any) -> None:
        await panel.dar_bienvenida(event)
