# ═══════════════════════════════════════════════════════════
# migrations/env.py — Entorno de ejecución de Alembic
# Lee configuración desde .env y registra TODOS los modelos.
# ═══════════════════════════════════════════════════════════
import asyncio
import os
import sys
from logging.config import fileConfig
from pathlib import Path

from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config

from alembic import context

# ── Resolver el path para importar el paquete app ─────────────
# Esto permite ejecutar alembic desde: backend/
sys.path.insert(0, str(Path(__file__).parent.parent))

# Cargar variables de entorno desde .env (prioridad: variable de entorno > .env)
from dotenv import load_dotenv
load_dotenv(Path(__file__).parent.parent.parent / ".env", override=False)

# ── Importar configuración de la app ──────────────────────────
from app.config import settings

# ── Importar Base ORM + TODOS los modelos ────────────────────
# Es crítico importar todos los modelos para que Alembic los detecte
from app.database import Base
import app.models  # noqa: F401 — registra todos los modelos en Base.metadata

# ── Configuración de logging de Alembic ───────────────────────
config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# ── Metadata del schema ───────────────────────────────────────
target_metadata = Base.metadata


# ── URL de base de datos ──────────────────────────────────────
def get_url() -> str:
    """
    Retorna la URL de BD sincrónica para Alembic.
    Alembic NO soporta asyncpg directamente — usa psycopg2.
    """
    return settings.DATABASE_URL_SYNC


# ════════════════════════════════════════════════════════════════
# Modo OFFLINE (sin conexión activa — genera SQL puro)
# ════════════════════════════════════════════════════════════════
def run_migrations_offline() -> None:
    """
    Ejecuta migraciones en modo offline (sin conectar a la BD).
    Genera un script SQL que puede aplicarse manualmente.
    Útil para producción con revisión DBA.
    """
    url = get_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
        compare_server_default=True,
        # Ignorar tablas de Alembic (la tabla alembic_version)
        include_schemas=False,
    )

    with context.begin_transaction():
        context.run_migrations()


# ════════════════════════════════════════════════════════════════
# Modo ONLINE (con conexión real a PostgreSQL)
# ════════════════════════════════════════════════════════════════
def do_run_migrations(connection: Connection) -> None:
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        compare_type=True,
        compare_server_default=True,
        # Incluir en autogenerate solo tablas de HCE (excluir las de Orthanc)
        include_schemas=False,
        # Función para filtrar tablas externas
        include_object=_include_object,
    )

    with context.begin_transaction():
        context.run_migrations()


def _include_object(object, name, type_, reflected, compare_to):
    """
    Filtro para autogenerate: solo incluir tablas del schema HCE.
    Excluye tablas de Orthanc u otras herramientas externas.
    """
    # Lista de tablas a EXCLUIR del autogenerate
    TABLAS_EXCLUIDAS = {
        "orthanc_changes",
        "orthanc_patientrecyclingorder",
        "orthanc_resources",
        "spatial_ref_sys",  # PostGIS
    }
    if type_ == "table" and name in TABLAS_EXCLUIDAS:
        return False
    return True


async def run_async_migrations() -> None:
    """Ejecuta migraciones usando motor async SQLAlchemy."""
    connectable = async_engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
        url=get_url().replace("psycopg2", "asyncpg").replace(
            "postgresql+asyncpg", "postgresql+asyncpg"
        ),
    )

    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)

    await connectable.dispose()


def run_migrations_online() -> None:
    """Punto de entrada para migraciones online (sincrónico para Alembic)."""
    from sqlalchemy import create_engine

    connectable = create_engine(
        get_url(),
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        do_run_migrations(connection)


# ── Punto de entrada principal ────────────────────────────────
if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
