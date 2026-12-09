"""Persistencia SQLite de los ajustes, aislados por comunidad y, si se quiere, por chat."""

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


@dataclass(frozen=True)
class BienvenidaChat:
    """Lo que un chat cambia respecto a la bienvenida de su comunidad (None: lo de la comunidad)."""

    activa: bool | None
    plantilla: str | None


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
            conexion.execute(
                """
                CREATE TABLE IF NOT EXISTS bienvenidas_chat (
                    com_id TEXT NOT NULL,
                    chat_id TEXT NOT NULL,
                    activa INTEGER CHECK (activa IN (0, 1)),
                    plantilla TEXT CHECK (plantilla IS NULL OR length(trim(plantilla)) > 0),
                    PRIMARY KEY (com_id, chat_id)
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

    def obtener_bienvenida_chat(self, com_id: str, chat_id: str) -> BienvenidaChat | None:
        with self._conexion() as conexion:
            fila = conexion.execute(
                "SELECT activa, plantilla FROM bienvenidas_chat WHERE com_id = ? AND chat_id = ?",
                (com_id, chat_id),
            ).fetchone()
        if fila is None:
            return None
        return BienvenidaChat(None if fila[0] is None else bool(fila[0]), fila[1])

    def guardar_bienvenida_chat(self, com_id: str, chat_id: str, propia: BienvenidaChat) -> None:
        with self._conexion() as conexion:
            conexion.execute(
                """
                INSERT INTO bienvenidas_chat (com_id, chat_id, activa, plantilla)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(com_id, chat_id) DO UPDATE SET
                    activa = excluded.activa,
                    plantilla = excluded.plantilla
                """,
                (
                    com_id,
                    chat_id,
                    None if propia.activa is None else int(propia.activa),
                    propia.plantilla,
                ),
            )

    def quitar_bienvenida_chat(self, com_id: str, chat_id: str) -> None:
        with self._conexion() as conexion:
            conexion.execute(
                "DELETE FROM bienvenidas_chat WHERE com_id = ? AND chat_id = ?",
                (com_id, chat_id),
            )

    def bienvenida_de_chat(self, com_id: str, chat_id: str) -> Bienvenida:
        """La que vale en ese chat: lo que el chat cambie y, lo demás, lo de la comunidad."""
        comunidad = self.obtener_bienvenida(com_id)
        propia = self.obtener_bienvenida_chat(com_id, chat_id)
        if propia is None:
            return comunidad
        return Bienvenida(
            comunidad.activa if propia.activa is None else propia.activa,
            propia.plantilla or comunidad.plantilla,
        )
