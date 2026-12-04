FROM python:3.13-slim

WORKDIR /app

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY pyproject.toml README.md ./
COPY zarpa_panel ./zarpa_panel

RUN useradd --system --create-home zarpa-panel \
    && mkdir -p /app/datos \
    && chown zarpa-panel:zarpa-panel /app/datos

USER zarpa-panel

VOLUME ["/app/datos"]
ENV PYTHONUNBUFFERED=1

CMD ["python", "-m", "zarpa_panel"]
