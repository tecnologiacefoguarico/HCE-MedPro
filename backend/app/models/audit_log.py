# ═══════════════════════════════════════════════════════════
# app/models/audit_log.py — Bitácora de Auditoría Médica
# Sistema de Historia Clínica Electrónica — HCE-MedPro
#
# CRÍTICO: En sistemas médicos la auditoría es obligatoria.
# Cada acción sobre datos clínicos debe quedar registrada.
# ═══════════════════════════════════════════════════════════
from __future__ import annotations

from datetime import datetime
from typing import Optional, Any

from sqlalchemy import (
    Boolean, DateTime, Enum, ForeignKey, String,
    Text, Index, func,
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
import uuid

from app.database import Base


# ── Clasificación de acciones auditadas ──────────────────────
class AccionAudit(str):
    # Autenticación
    LOGIN_OK      = "LOGIN_OK"
    LOGIN_FALLIDO = "LOGIN_FALLIDO"
    LOGOUT        = "LOGOUT"
    TOKEN_RENOVADO = "TOKEN_RENOVADO"
    CUENTA_BLOQUEADA = "CUENTA_BLOQUEADA"

    # Pacientes
    PACIENTE_CREADO     = "PACIENTE_CREADO"
    PACIENTE_CONSULTADO = "PACIENTE_CONSULTADO"
    PACIENTE_ACTUALIZADO = "PACIENTE_ACTUALIZADO"
    PACIENTE_DESACTIVADO = "PACIENTE_DESACTIVADO"

    # Consultas clínicas
    CONSULTA_CREADA     = "CONSULTA_CREADA"
    CONSULTA_ACTUALIZADA = "CONSULTA_ACTUALIZADA"
    CONSULTA_FIRMADA    = "CONSULTA_FIRMADA"

    # PACS
    DICOM_CONSULTADO   = "DICOM_CONSULTADO"
    DICOM_ASOCIADO     = "DICOM_ASOCIADO"

    # Informes
    INFORME_GENERADO   = "INFORME_GENERADO"
    INFORME_DESCARGADO = "INFORME_DESCARGADO"

    # Adjuntos de consulta
    ADJUNTO_CREADO      = "ADJUNTO_CREADO"
    ADJUNTO_DESCARGADO  = "ADJUNTO_DESCARGADO"
    ADJUNTO_ELIMINADO   = "ADJUNTO_ELIMINADO"
    DICTADO_TRANSCRITO = "DICTADO_TRANSCRITO"

    # Administración
    USUARIO_CREADO     = "USUARIO_CREADO"
    USUARIO_MODIFICADO = "USUARIO_MODIFICADO"
    USUARIO_DESBLOQUEADO = "USUARIO_DESBLOQUEADO"
    USUARIO_DESACTIVADO = "USUARIO_DESACTIVADO"


ACCIONES_ENUM = (
    "LOGIN_OK", "LOGIN_FALLIDO", "LOGOUT", "TOKEN_RENOVADO", "CUENTA_BLOQUEADA",
    "PACIENTE_CREADO", "PACIENTE_CONSULTADO", "PACIENTE_ACTUALIZADO", "PACIENTE_DESACTIVADO",
    "CONSULTA_CREADA", "CONSULTA_ACTUALIZADA", "CONSULTA_FIRMADA",
    "DICOM_CONSULTADO", "DICOM_ASOCIADO",
    "INFORME_GENERADO", "INFORME_DESCARGADO",
    "ADJUNTO_CREADO", "ADJUNTO_DESCARGADO",     "ADJUNTO_ELIMINADO", "DICTADO_TRANSCRITO",
    "USUARIO_CREADO", "USUARIO_MODIFICADO", "USUARIO_DESBLOQUEADO", "USUARIO_DESACTIVADO",
)

RECURSOS_ENUM = (
    "sistema", "paciente", "consulta",
    "mastologia", "cirugia_general", "ginecologia_obstetricia",
    "dicom", "adjunto", "informe", "usuario", "audit_log",
)


class AuditLog(Base):
    """
    Bitácora de auditoría inmutable del sistema HCE-MedPro.

    Reglas:
    - NO hereda TimestampMixin (no tiene updated_at, solo timestamp de creación).
    - Los registros NUNCA se modifican ni eliminan (append-only).
    - Los campos de usuario son opcionales para capturar eventos de sistema
      o intentos de login con usuario desconocido.
    - El campo `metadatos` permite capturar contexto adicional en formato JSON.
    """

    __tablename__ = "audit_logs"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )

    # ── ¿Quién lo hizo? ───────────────────────────────────────
    id_usuario: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("usuarios.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        comment="NULL si el evento ocurre antes/sin autenticación"
    )
    nombre_usuario: Mapped[Optional[str]] = mapped_column(
        String(200), nullable=True,
        comment="Desnormalizado para conservar el nombre incluso si se elimina el usuario"
    )
    rol_usuario: Mapped[Optional[str]] = mapped_column(
        String(50), nullable=True,
        comment="Rol en el momento del evento (puede cambiar con el tiempo)"
    )

    # ── ¿Qué hizo? ────────────────────────────────────────────
    accion: Mapped[str] = mapped_column(
        Enum(*ACCIONES_ENUM, name="accion_audit_enum"),
        nullable=False,
        index=True,
    )
    recurso: Mapped[str] = mapped_column(
        Enum(*RECURSOS_ENUM, name="recurso_audit_enum"),
        nullable=False,
        index=True,
        comment="Tipo de recurso afectado por la acción"
    )
    id_recurso: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True, index=True,
        comment="ID del recurso afectado (paciente, consulta, etc.)"
    )

    # ── ¿Cuándo y desde dónde? ────────────────────────────────
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        index=True,
        comment="Momento exacto del evento (zona horaria incluida)"
    )
    ip_address: Mapped[Optional[str]] = mapped_column(
        String(45), nullable=True,
        comment="IPv4 o IPv6 del cliente"
    )
    user_agent: Mapped[Optional[str]] = mapped_column(
        String(300), nullable=True
    )

    # ── ¿Cómo resultó? ────────────────────────────────────────
    exitoso: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True,
        comment="True = acción completada exitosamente"
    )
    mensaje_error: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True,
        comment="Descripción del error si exitoso=False"
    )

    # ── Contexto adicional ────────────────────────────────────
    metadatos: Mapped[Optional[dict[str, Any]]] = mapped_column(
        JSONB, nullable=True,
        comment="JSON con contexto adicional (cambios, datos de la petición, etc.)"
    )

    # ── Índices compuestos para consultas frecuentes ──────────
    __table_args__ = (
        Index("idx_audit_usuario_tiempo", "id_usuario", "timestamp"),
        Index("idx_audit_recurso_id", "recurso", "id_recurso"),
        Index("idx_audit_accion_tiempo", "accion", "timestamp"),
    )

    def __repr__(self) -> str:
        return (
            f"<AuditLog {self.accion} | "
            f"usuario={self.nombre_usuario} | "
            f"exitoso={self.exitoso} | "
            f"ts={self.timestamp}>"
        )
