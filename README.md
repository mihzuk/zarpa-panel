# Zarpa Panel

Panel de configuración de bots de AltAmino basado en [Zarpa](https://github.com/mihzuk/zarpa).
Permite al staff configurar funciones acotadas desde el chat y probar lecturas permitidas de Zarpa,
sin editar código ni exponer llamadas arbitrarias a la API.

La primera versión configura mensajes de bienvenida cuando alguien entra a un chat grupal. Cada
comunidad guarda sus propios ajustes en SQLite. El staff también puede comprobar desde Amino que
Zarpa lee su perfil y el chat actual.

## Requisitos

- Python 3.11 o más nuevo.
- Una cuenta de AltAmino dedicada al bot, con acceso a los chats donde se usará.
- El Device ID fijo de esa cuenta.

## Instalar y arrancar

```powershell
py -3.13 -m venv .venv
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -m pip install -e . -r requirements-dev.txt
```

Completa `PANEL_EMAIL`, `PANEL_PASSWORD` y `PANEL_DEVICE_ID` en `.env`. Mantén el mismo Device ID
entre reinicios. Comprueba los campos sin iniciar sesión y arranca el panel:

```powershell
.\.venv\Scripts\python.exe -m zarpa_panel --check-config
.\.venv\Scripts\python.exe -m zarpa_panel
```

El panel no acepta contraseñas ni tokens dentro de Amino. Las credenciales solo se configuran en el
entorno donde se ejecuta.

## Comandos en Amino

Los comandos se usan en un chat grupal de la comunidad y solo los puede ejecutar su staff:

| Comando | Acción |
|---|---|
| `!panel bienvenida ver` | Muestra el estado y el texto configurado. |
| `!panel bienvenida activar` | Activa la bienvenida en esa comunidad. |
| `!panel bienvenida apagar` | La desactiva sin borrar el texto. |
| `!panel bienvenida texto <mensaje>` | Guarda el texto de bienvenida. |
| `!panel bienvenida probar` | Envía una vista previa al chat actual. |
| `!panel bienvenida aquí activar` / `apagar` | La enciende o apaga solo en este chat. |
| `!panel bienvenida aquí texto <mensaje>` | Da a este chat su propio mensaje. |
| `!panel bienvenida aquí ver` / `probar` | Lo que vale en este chat y su vista previa. |
| `!panel bienvenida aquí quitar` | El chat vuelve a usar la de la comunidad. |
| `!panel prueba perfil` | Lee el perfil del staff que ejecuta la prueba. |
| `!panel prueba chat` | Lee el chat actual y su cantidad de miembros. |

El texto acepta `{usuario}`, que menciona a quien entra (le llega el aviso, como al etiquetar
desde la app), y `{id_usuario}`. La vista previa no cambia el estado de activación. Lo que un
chat no cambie con `aquí` lo toma de la comunidad.
El texto admite hasta 1000 caracteres. Si entran varias personas al mismo chat en pocos segundos,
el panel las saluda en un solo mensaje (`{usuario}` pasa a ser «Ana, Leo y Sol»), para no llenar
el chat durante una oleada de cuentas.
Las pruebas son de solo lectura, solo para staff y están limitadas al perfil del ejecutor y al chat
actual; no aceptan IDs ni llamadas arbitrarias.

## Docker

```powershell
Copy-Item .env.example .env
docker compose up -d --build
docker compose logs -f
```

Compose conserva la base de datos en un volumen persistente. La imagen se ejecuta como usuario sin privilegios.
Para publicar imágenes se usa una versión de GitHub; no se configura despliegue a un servidor.

## Desarrollo

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -t . -v
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m mypy
.\.venv\Scripts\python.exe -m coverage run -m unittest discover -s tests -t .
.\.venv\Scripts\python.exe -m coverage report
```

Consulta [CONTRIBUTING.md](CONTRIBUTING.md) para el flujo de cambios y [SECURITY.md](SECURITY.md)
para reportar problemas de seguridad.
