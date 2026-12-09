"""Punto de entrada para ejecutar el panel."""

import argparse
import asyncio
import logging
import sys

from zarpa import AsyncClient

from zarpa_panel.app import registrar_eventos
from zarpa_panel.config import Configuracion
from zarpa_panel.panel import Panel
from zarpa_panel.repositorio import Repositorio

log = logging.getLogger("zarpa_panel")


async def arrancar(configuracion: Configuracion) -> None:
    cliente = AsyncClient(deviceId=configuracion.device_id)
    repositorio = Repositorio(configuracion.ruta_db)
    panel = Panel(repositorio, lambda: cliente.me.auid if cliente.me else None)
    registrar_eventos(cliente, panel)
    try:
        # Zarpa renueva sola la sesión si caduca y repite las lecturas si el servidor falla.
        await cliente.login(configuracion.correo, configuracion.clave)
        log.info("Sesión iniciada; esperando comandos y entradas a los chats.")
        await cliente.socket_wait()
    finally:
        await cliente.close()


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Panel de configuración de bots de AltAmino.")
    parser.add_argument(
        "--check-config",
        action="store_true",
        help="comprueba las variables de inicio sin iniciar sesión",
    )
    argumentos = parser.parse_args(argv)
    configuracion = Configuracion.desde_entorno()
    faltantes = configuracion.faltantes()
    if faltantes:
        print(f"Falta {', '.join(faltantes)}.", file=sys.stderr)
        raise SystemExit(1)
    if argumentos.check_config:
        print("Configuración válida. No se inició sesión.")
        return
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    asyncio.run(arrancar(configuracion))
