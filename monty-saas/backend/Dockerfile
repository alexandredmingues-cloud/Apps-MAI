FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# apksigner + openssl sont requis pour vérifier cryptographiquement les APK publiés.
# Sans eux, l'API refuse (fail-closed) tout upload APK.
RUN apt-get update \
    && apt-get install -y --no-install-recommends apksigner openssl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY alembic.ini .
COPY alembic ./alembic
COPY app ./app
COPY scripts ./scripts
COPY storage ./storage

EXPOSE 8000

HEALTHCHECK --interval=15s --timeout=5s --start-period=20s --retries=3 \
  CMD python -c "import os, urllib.request; urllib.request.urlopen(f'http://127.0.0.1:{os.environ.get(\"PORT\", \"8000\")}/api/v1/health', timeout=3)"

CMD ["sh", "-c", "if [ -n \"$DATABASE_URL_SYNC\" ] || [ -n \"$DATABASE_URL\" ]; then alembic upgrade head && python scripts/provision_rls_context_secret.py; fi && uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
