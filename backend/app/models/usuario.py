# ═══════════════════════════════════════════════════════════
# app/models/usuario.py — Modelo de Usuario + Tokens
# Sistema de Historia Clínica Electrónica — HCE-MedPro
# ═══════════════════════════════════════════════════════════
from __future__ import annotations

from datetime import datetime
from typing import Optional, TYPE_CHECKING

from sqlalchemy import (
    Boolean, DateTime, Enum, ForeignKey, Integer,
    String, Text, UniqueConstraint, Index, func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
import uuid

from app.database import Base, TimestampMixin

if TYPE_CHECKING:
    pass


# ── Enum de roles clínicos ────────────────────────────────────
ROLES_VALIDOS = (
    "ARQUITECTO_SISTEMA",
    "MEDICO_MASTOLOGIA",
    "MEDICO_CIRUGIA",
    "MEDICO_GINECO_OBSTETRICIA",
    "ENFERMERIA",
    "LECTURA",
)


class Usuario(Base, TimestampMixin):
    """
    Entidad de usuario del sistema HCE-MedPro.

    Reglas de seguridad:
    - La contraseña NUNCA se almacena en texto plano (bcrypt factor 12).
    - El refresh token se guarda hasheado; solo el token raw se entrega al cliente.
    - El bloqueo ocurre automáticamente tras 5 intentos fallidos consecutivos.
    - El desbloqueo manual es potestad exclusiva del ARQUITECTO_SISTEMA.
    """

    __tablename__ = "usuarios"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )

    # ── Identificación ────────────────────────────────────────
    cedula: Mapped[str] = mapped_column(
        String(25), unique=True, nullable=False, index=True,
        comment="Cédula de identidad del médico/personal"
    )
    correo: Mapped[str] = mapped_column(
        String(150), unique=True, nullable=False, index=True,
        comment="Correo institucional — usado para login"
    )
    nombres: Mapped[str] = mapped_column(String(100), nullable=False)
    apellidos: Mapped[str] = mapped_column(String(100), nullable=False)
    especialidad: Mapped[Optional[str]] = mapped_column(
        String(150), nullable=True,
        comment="Especialidad médica (ej: Mastología, Cirugía General)"
    )
    registro_medico: Mapped[Optional[str]] = mapped_column(
        String(50), nullable=True,
        comment="Número de registro médico/tarjeta profesional"
    )

    # ── Seguridad ─────────────────────────────────────────────
    password_hash: Mapped[str] = mapped_column(
        String(200), nullable=False,
        comment="Hash bcrypt (factor 12). NUNCA texto plano."
    )
    rol: Mapped[str] = mapped_column(
        Enum(*ROLES_VALIDOS, name="rol_usuario_enum"),
        nullable=False,
        comment="Rol RBAC que determina los permisos del usuario"
    )

    # ── Control de acceso y bloqueo ───────────────────────────
    activo: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True,
        comment="False = usuario desactivado, no puede ingresar"
    )
    bloqueado: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False,
        comment="True = bloqueado por intentos fallidos. Solo admin desbloquea."
    )
    intentos_fallidos: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0,
        comment="Contador de intentos de login fallidos consecutivos (máx 5)"
    )
    bloqueado_hasta: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True,
        comment="Timestamp de bloqueo temporal (se libera solo tras este tiempo)"
    )
    ultimo_login: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    ultimo_cambio_password: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True,
        server_default=func.now()
    )

    # ── Refresh Tokens ────────────────────────────────────────
    # Relación 1:N — un usuario puede tener múltiples sesiones activas
    refresh_tokens: Mapped[list["RefreshToken"]] = relationship(
        "RefreshToken",
        back_populates="usuario",
        cascade="all, delete-orphan",
        lazy="select",
    )

    # ── Índices adicionales ───────────────────────────────────
    __table_args__ = (
        Index("idx_usr_correo_activo", "correo", "activo"),
        Index("idx_usr_rol", "rol"),
    )

    # ── Propiedades calculadas ────────────────────────────────
    @property
    def nombre_completo(self) -> str:
        return f"{self.apellidos.upper()}, {self.nombres}"

    @property
    def esta_bloqueado(self) -> bool:
        """Verifica si el usuario está bajo bloqueo activo."""
        if not self.bloqueado:
            return False
        if self.bloqueado_hasta and datetime.now(tz=self.bloqueado_hasta.tzinfo) > self.bloqueado_hasta:
            # El bloqueo temporal ya venció
            return False
        return True

    def __repr__(self) -> str:
        return f"<Usuario {self.correo} | rol={self.rol} | activo={self.activo}>"


class RefreshToken(Base):
    """
    Tabla de refresh tokens rotativos.

    Cada login genera un nuevo token. Al renovar el access token,
    el refresh token se invalida y se genera uno nuevo (rotación).
    Solo se almacena el HASH del token para evitar robo de BD.
    """

    __tablename__ = "refresh_tokens"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    id_usuario: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("usuarios.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    token_hash: Mapped[str] = mapped_column(
        String(200), nullable=False,
        comment="Hash bcrypt del token raw. El cliente guarda el raw."
    )
    ip_origen: Mapped[Optional[str]] = mapped_column(String(45), nullable=True)
    user_agent: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    creado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    expira_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False,
        comment="Fecha/hora de expiración (30 días desde creación)"
    )
    usado: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False,
        comment="True = ya fue usado para renovar. Invalida el token."
    )
    revocado: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False,
        comment="True = revocado manualmente (logout). No usable."
    )

    # ── Relación ──────────────────────────────────────────────
    usuario: Mapped[Usuario] = relationship("Usuario", back_populates="refresh_tokens")

    __table_args__ = (
        Index("idx_rt_usuario_vigente", "id_usuario", "usado", "revocado"),
    )

    @property
    def es_valido(self) -> bool:
        """Verifica si el token no ha sido usado, revocado ni expirado."""
        from datetime import timezone
        ahora = datetime.now(tz=timezone.utc)
        return (
            not self.usado
            and not self.revocado
            and self.expira_en > ahora
        )

    def __repr__(self) -> str:
        return f"<RefreshToken usuario={self.id_usuario} usado={self.usado}>"
