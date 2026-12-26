# ═══════════════════════════════════════════════════════════
# app/config.py — Configuración centralizada HCE-MedPro
# ═══════════════════════════════════════════════════════════
from pydantic_settings import BaseSettings
from pydantic import field_validator
import os


class Settings(BaseSettings):
    # ── General ──────────────────────────────────────────
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"   # development | staging | production
    DEBUG: bool = False

    # ── Base de datos PostgreSQL ──────────────────────────
    POSTGRES_HOST: str = "postgres"
    POSTGRES_PORT: int = 5432
    POSTGRES_DB: str = "hce_medpro"
    POSTGRES_USER: str = "hce_user"
    POSTGRES_PASSWORD: str

    @property
    def DATABASE_URL(self) -> str:
        return (
            f"postgresql+asyncpg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )

    @property
    def DATABASE_URL_SYNC(self) -> str:
        """Para Alembic (sincrónico)."""
        return (
            f"postgresql+psycopg2://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )

    # ── Seguridad JWT ─────────────────────────────────────
    SECRET_KEY: str                            # Mínimo 64 caracteres hex
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 480    # 8 horas = 1 turno médico
    REFRESH_TOKEN_EXPIRE_DAYS: int = 30

    # ── Cifrado datos sensibles ───────────────────────────
    ENCRYPTION_KEY: str                        # Fernet key (base64)

    # ── CORS / Hosts ──────────────────────────────────────
    ALLOWED_ORIGINS: list[str] = ["http://localhost:3000"]
    ALLOWED_HOSTS: list[str] = ["localhost", "127.0.0.1"]

    # ── Orthanc PACS ──────────────────────────────────────
    ORTHANC_URL: str = "http://orthanc:8042"
    ORTHANC_USER: str = "hce_backend"
    ORTHANC_PASS: str

    # ── OHIF Viewer ───────────────────────────────────────
    OHIF_VIEWER_URL: str = "http://localhost/viewer"

    # ── Respaldos ─────────────────────────────────────────
    BACKUP_PATH: str = "/var/backups/hce"
    BACKUP_RETENTION_DAYS: int = 90

    # ── Adjuntos de consulta (imágenes / imagenología) ────
    ADJUNTOS_MAX_TAMANO_MB: int = 25              # límite por archivo (MB)
    ADJUNTOS_MAX_POR_CONSULTA: int = 20           # límite de adjuntos por consulta
    ADJUNTOS_MIMES_PERMITIDOS: list[str] = [
        "image/png",
        "image/jpeg",
        "image/webp",
        "application/pdf",
        "image/dicom",                            # .dcm suelto (sin pasar por Orthanc)
    ]
    ADJUNTOS_STORAGE: str = "db"                  # "db" | "volume" (futuro NFS/S3)

    # ── Sub‑sistema de voz (dictado y transcripción whisper.cpp) ──
    VOICE_MODE_DEFAULT: str = "whisper"              # "whisper" (whisper.cpp local)
    WHISPER_URL: str = "http://whisper:9000/inference"
    WHISPER_TIMEOUT: int = 120                       # seg, transcripciones largas
    WHISPER_ENABLED: bool = True
    WHISPER_MODEL: str = "small-q5_1"                # base-q5_1 | small-q5_1
    WHISPER_THREADS: int = 3                         # hilos CPU para whisper-server
    VOZ_AUDIT_LOG: bool = True                       # registrar DICTADO_TRANSCRITO

    # ── Nombre institución ────────────────────────────────
    NOMBRE_INSTITUCION: str = "Consulta Especializada"
    CIUDAD_INSTITUCION: str = "Bogotá D.C."

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True


settings = Settings()
