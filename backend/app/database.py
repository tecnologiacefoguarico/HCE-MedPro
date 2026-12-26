# ═══════════════════════════════════════════════════════════
# app/database.py — Conexión PostgreSQL con SQLAlchemy async
# ═══════════════════════════════════════════════════════════
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy import DateTime, func, text
from datetime import datetime
from typing import AsyncGenerator
from app.config import settings
import logging

logger = logging.getLogger(__name__)

# ── Motor async ───────────────────────────────────────────────
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,
    pool_size=10,
    max_overflow=20,
    pool_pre_ping=True,       # Verificar conexión antes de usar
    pool_recycle=3600,        # Reciclar conexiones cada hora
    connect_args={
        "server_settings": {
            "application_name": "hce_medpro",
            "timezone": "America/Bogota",
        }
    },
)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)


# ── Clase base para todos los modelos ORM ────────────────────
class Base(DeclarativeBase):
    """Base declarativa para todos los modelos SQLAlchemy del HCE."""
    pass


class TimestampMixin:
    """
    Mixin de timestamps automáticos.
    Incluir en todos los modelos para trazabilidad temporal.
    """
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )


# ── Dependencia de sesión para FastAPI ───────────────────────
async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    Inyección de dependencia de base de datos.
    Uso: db: AsyncSession = Depends(get_db)
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


# ── Inicialización de BD ──────────────────────────────────────
async def init_db() -> None:
    """
    Verificar conectividad con PostgreSQL al iniciar y asegurar extensiones.
    Las migraciones se ejecutan con Alembic, no aquí.
    """
    try:
        async with engine.begin() as conn:
            await conn.execute(text("SELECT 1"))
            await conn.execute(text("CREATE EXTENSION IF NOT EXISTS unaccent"))
        logger.info("✅ Conexión a PostgreSQL establecida correctamente y extensión unaccent verificada")
    except Exception as e:
        logger.error(f"❌ Error conectando a PostgreSQL: {e}")
        raise

