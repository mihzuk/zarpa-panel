"""Persistencia SQLite de los ajustes aislados por comunidad."""

import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator

from zarpa_panel.textos import PLANTILLA_INICIAL


@dataclass(frozen=True)
class Bienvenida:
    activa: bool
    plantilla: str


class Repositorio:
    def __init__(self, ruta: Path):
        self.ruta = ruta
        self.ruta.parent.mkdir(parents=True, exist_ok=True)
        with self._conexion() as conexion:
            conexion.execute(
                """
                CREATE TABLE IF NOT EXISTS bienvenidas (
                    com_id TEXT PRIMARY KEY NOT NULL,
                    activa INTEGER NOT NULL DEFAULT 0 CHECK (activa IN (0, 1)),
                    plantilla TEXT NOT NULL CHECK (length(trim(plantilla)) > 0)
                )
                """
            )

    @contextmanager
    def _conexion(self) -> Iterator[sqlite3.Connection]:
        conexion = sqlite3.connect(self.ruta)
        try:
            with conexion:
                yield conexion
        finally:
            conexion.close()

    def obtener_bienvenida(self, com_id: str) -> Bienvenida:
        with self._conexion() as conexion:
            fila = conexion.execute(
                "SELECT activa, plantilla FROM bienvenidas WHERE com_id = ?",
                (com_id,),
            ).fetchone()
        if fila is None:
            return Bienvenida(False, PLANTILLA_INICIAL)
        return Bienvenida(bool(fila[0]), str(fila[1]))

    def guardar_bienvenida(self, com_id: str, bienvenida: Bienvenida) -> None:
        with self._conexion() as conexion:
            conexion.execute(
                """
                INSERT INTO bienvenidas (com_id, activa, plantilla)
                VALUES (?, ?, ?)
                ON CONFLICT(com_id) DO UPDATE SET
                    activa = excluded.activa,
                    plantilla = excluded.plantilla
                """,
                (com_id, int(bienvenida.activa), bienvenida.plantilla),
            )
