# Contribuir

Gracias por ayudar a mejorar Zarpa Panel. Los cambios deben mantener la configuración aislada por
comunidad, limitarse a acciones explícitas y evitar llamadas arbitrarias a AltAmino.

## Preparar el entorno

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e . -r requirements-dev.txt
```

Copia `.env.example` a `.env` solo si necesitas probar el inicio local. No incluyas credenciales,
Device IDs ni bases de datos en cambios o reportes.

## Antes de abrir un pull request

Ejecuta las comprobaciones pertinentes:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -t . -v
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m mypy
.\.venv\Scripts\python.exe -m coverage run -m unittest discover -s tests -t .
.\.venv\Scripts\python.exe -m coverage report
.\.venv\Scripts\pip-audit.exe -r requirements.txt
```

Las pruebas deben ejecutarse sin conectarse a AltAmino. Para el arranque y el registro de eventos,
usa dobles del cliente y verifica que cada evento se delegue al panel sin abrir sockets reales.
Añade pruebas enfocadas para cada comportamiento nuevo y mantén una cobertura mínima del 90 %.

## Actualizar dependencias

Las versiones instalables se fijan con hashes en los archivos de requisitos. Para actualizarlas,
usa un entorno limpio y vuelve a generar los dos archivos:

```powershell
.\.venv\Scripts\pip-compile.exe --generate-hashes --allow-unsafe --output-file requirements.txt requirements.in
.\.venv\Scripts\pip-compile.exe --generate-hashes --allow-unsafe --output-file requirements-dev.txt requirements-dev.in
```

## Cambios y revisiones

- Escribe el código y la documentación en español.
- Sigue la estructura existente y reutiliza Zarpa como dependencia pública.
- Usa commits convencionales con una descripción breve en español (`feat:`, `fix:`, `docs:`,
  `test:`, `ci:` o `chore:`).
- Describe el comportamiento, las pruebas ejecutadas y cualquier limitación en el pull request.
- No despliegues cambios a servicios externos desde una contribución.

Para vulnerabilidades, sigue el proceso privado descrito en [SECURITY.md](SECURITY.md).
