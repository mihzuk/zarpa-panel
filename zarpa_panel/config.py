"""Configuración de inicio y lectura del archivo .env."""

import os
from dataclasses import dataclass
from pathlib import Path

RUTA_DB = Path("datos") / "panel.sqlite3"


def cargar_env(ruta: Path = Path(".env")) -> None:
    """Carga pares CLAVE=valor sin reemplazar variables ya definidas."""
    if not ruta.is_file():
        return
    with ruta.open(encoding="utf-8") as archivo:
        for linea in archivo:
            linea = linea.strip()
            if not linea or linea.startswith("#") or "=" not in linea:
                continue
            clave, valor = linea.split("=", 1)
            valor = valor.strip()
            if len(valor) >= 2 and valor[0] == valor[-1] and valor[0] in "\"'":
                valor = valor[1:-1]
            os.environ.setdefault(clave.strip(), valor)


@dataclass(frozen=True)
class Configuracion:
    correo: str
    clave: str
    device_id: str | None
    ruta_db: Path

    @classmethod
    def desde_entorno(cls) -> "Configuracion":
        cargar_env()
        return cls(
            correo=os.environ.get("PANEL_EMAIL", "").strip(),
            clave=os.environ.get("PANEL_PASSWORD", ""),
            device_id=os.environ.get("PANEL_DEVICE_ID", "").strip() or None,
            ruta_db=Path(os.environ.get("PANEL_DB", "").strip() or RUTA_DB),
        )

    def faltantes(self) -> tuple[str, ...]:
        faltantes = []
        if not self.correo:
            faltantes.append("PANEL_EMAIL")
        if not self.clave:
            faltantes.append("PANEL_PASSWORD")
        return tuple(faltantes)
