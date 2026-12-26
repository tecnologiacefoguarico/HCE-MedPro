# ─── Etapa 1: Construcción ────────────────────────────────────
FROM python:3.11-slim-bookworm AS builder

WORKDIR /app

# Dependencias del sistema (incluidas herramientas de compilación y librerías WeasyPrint)
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc libpq-dev libffi-dev libxml2-dev libxslt1-dev \
    && rm -rf /var/lib/apt/lists/*

# Instalar dependencias Python
COPY requirements.txt .
# Upgrade pip before installing dependencies to avoid resolution issues
RUN pip install --upgrade pip && pip install --user --no-cache-dir -r requirements.txt

# ─── Etapa 2: Producción ──────────────────────────────────────
FROM python:3.11-slim-bookworm

WORKDIR /app

# Dependencias runtime (incluidas librerías WeasyPrint compartidas y ffmpeg para audio ASR)
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 curl ffmpeg \
    libcairo2 \
    libpango-1.0-0 \
    libpangocairo-1.0-0 \
    libpangoft2-1.0-0 \
    libglib2.0-0 \
    libjpeg62-turbo \
    libopenjp2-7 \
    libgdk-pixbuf-2.0-0 \
    shared-mime-info \
    && rm -rf /var/lib/apt/lists/*

# Usuario no-root para seguridad
RUN useradd -m -u 1001 hce_app

# Crear directorio de logs con permisos correctos antes de copiar archivos
RUN mkdir -p /app/logs && chown hce_app:hce_app /app/logs

# Copiar dependencias instaladas (después de crear usuario para que chown funcione)
COPY --from=builder /root/.local /home/hce_app/.local
RUN chown -R hce_app:hce_app /home/hce_app/.local

ENV PATH=/home/hce_app/.local/bin:$PATH

# Copiar código fuente y archivos de migración
COPY --chown=hce_app:hce_app ./app /app/app
COPY --chown=hce_app:hce_app ./alembic.ini /app/alembic.ini
COPY --chown=hce_app:hce_app ./migrations /app/migrations

# Cambiar propietario del PATH para usuario no-root
RUN chown -R hce_app:hce_app /app

# Cambiar a usuario no-root
USER hce_app

# Volumen para logs
VOLUME ["/app/logs"]

EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=30s --retries=3 \
  CMD curl -fs http://localhost:8000/health || exit 1

# Comando de inicio con workers múltiples
CMD ["uvicorn", "app.main:app", \
     "--host", "0.0.0.0", \
     "--port", "8000", \
     "--workers", "4", \
     "--proxy-headers", \
     "--forwarded-allow-ips", "*", \
     "--log-level", "info"]
