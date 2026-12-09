import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from zarpa_panel.cli import arrancar, main
from zarpa_panel.config import Configuracion, cargar_env
from zarpa_panel.panel import Panel


class PruebasConfiguracion(unittest.TestCase):
    def test_carga_env_sin_reemplazar_variables_existentes(self) -> None:
        with tempfile.TemporaryDirectory() as temporal:
            ruta = Path(temporal) / ".env"
            ruta.write_text(
                "# comentario\nPANEL_EMAIL=archivo@ejemplo.com\nPANEL_PASSWORD='secreto'\nMALFORMADO\n",
                encoding="utf-8",
            )
            with patch.dict(os.environ, {"PANEL_EMAIL": "entorno@ejemplo.com"}, clear=True):
                cargar_env(ruta)
                self.assertEqual(os.environ["PANEL_EMAIL"], "entorno@ejemplo.com")
                self.assertEqual(os.environ["PANEL_PASSWORD"], "secreto")

    def test_carga_env_ignora_archivo_ausente(self) -> None:
        with tempfile.TemporaryDirectory() as temporal:
            cargar_env(Path(temporal) / "ausente")

    def test_desde_entorno_y_campos_faltantes(self) -> None:
        with patch("zarpa_panel.config.cargar_env"), patch.dict(
            os.environ,
            {"PANEL_EMAIL": " bot@ejemplo.com ", "PANEL_PASSWORD": "clave", "PANEL_DB": "tmp.db"},
            clear=True,
        ):
            config = Configuracion.desde_entorno()
        self.assertEqual(config.correo, "bot@ejemplo.com")
        self.assertEqual(config.ruta_db, Path("tmp.db"))
        self.assertEqual(config.faltantes(), ())
        self.assertIsNone(config.device_id)

        incompleta = Configuracion("", "", None, Path("tmp.db"))
        self.assertEqual(incompleta.faltantes(), ("PANEL_EMAIL", "PANEL_PASSWORD"))


class PruebasCLI(unittest.TestCase):
    def test_avisa_si_faltan_credenciales(self) -> None:
        config = Configuracion("", "", None, Path("tmp.db"))
        salida = StringIO()
        with (
            patch("zarpa_panel.cli.Configuracion.desde_entorno", return_value=config),
            redirect_stderr(salida),
            self.assertRaises(SystemExit) as error,
        ):
            main([])
        self.assertEqual(error.exception.code, 1)
        self.assertIn("Falta PANEL_EMAIL, PANEL_PASSWORD", salida.getvalue())

    def test_check_config_no_inicia_sesion(self) -> None:
        config = Configuracion("bot@ejemplo.com", "clave", None, Path("tmp.db"))
        salida = StringIO()
        with (
            patch("zarpa_panel.cli.Configuracion.desde_entorno", return_value=config),
            redirect_stdout(salida),
        ):
            main(["--check-config"])
        self.assertIn("Configuración válida", salida.getvalue())

    def test_configuracion_valida_arranca_el_cliente(self) -> None:
        config = Configuracion("bot@ejemplo.com", "clave", None, Path("tmp.db"))
        with (
            patch("zarpa_panel.cli.Configuracion.desde_entorno", return_value=config),
            patch("zarpa_panel.cli.arrancar", new_callable=AsyncMock) as arrancar,
        ):
            main([])
        arrancar.assert_awaited_once_with(config)


class PruebasArranque(unittest.IsolatedAsyncioTestCase):
    async def test_arranca_cliente_y_conecta_dependencias_sin_red(self) -> None:
        config = Configuracion("bot@ejemplo.com", "clave", "device-fijo", Path("tmp.db"))
        cliente = SimpleNamespace(
            me=None,
            login=AsyncMock(),
            socket_wait=AsyncMock(),
            close=AsyncMock(),
        )

        with (
            patch("zarpa_panel.cli.AsyncClient", return_value=cliente) as construir_cliente,
            patch("zarpa_panel.cli.Repositorio") as construir_repositorio,
            patch("zarpa_panel.cli.registrar_eventos") as registrar,
        ):
            await arrancar(config)

        construir_cliente.assert_called_once_with(deviceId="device-fijo")
        construir_repositorio.assert_called_once_with(config.ruta_db)
        registrar.assert_called_once()
        cliente_registrado, panel = registrar.call_args.args
        self.assertIs(cliente_registrado, cliente)
        self.assertIsInstance(panel, Panel)
        self.assertIsNone(panel.id_del_bot())
        cliente.me = SimpleNamespace(auid="bot-1")
        self.assertEqual(panel.id_del_bot(), "bot-1")
        cliente.login.assert_awaited_once_with(config.correo, config.clave)
        cliente.socket_wait.assert_awaited_once()
        cliente.close.assert_awaited_once()

    async def test_cierra_el_cliente_aunque_falle_el_inicio_de_sesion(self) -> None:
        config = Configuracion("bot@ejemplo.com", "clave", None, Path("tmp.db"))
        cliente = SimpleNamespace(
            me=None,
            login=AsyncMock(side_effect=RuntimeError("sin red")),
            socket_wait=AsyncMock(),
            close=AsyncMock(),
        )
        with (
            patch("zarpa_panel.cli.AsyncClient", return_value=cliente),
            patch("zarpa_panel.cli.Repositorio"),
            patch("zarpa_panel.cli.registrar_eventos"),
            self.assertRaises(RuntimeError),
        ):
            await arrancar(config)
        cliente.close.assert_awaited_once()
        cliente.socket_wait.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()
