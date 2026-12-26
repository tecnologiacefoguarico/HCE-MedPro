# ═══════════════════════════════════════════════════════════
# app/models/__init__.py — Registro central de modelos ORM
# Importar TODOS los modelos aquí para que Alembic
# los detecte automáticamente en autogenerate.
# ═══════════════════════════════════════════════════════════
from app.models.models import (
    Paciente,
    Consulta,
    ConsultaMastologia,
    ConsultaCirugiaGeneral,
    ConsultaGinecologiaObstetricia,
    EstudioDICOM,
    AdjuntoConsulta,
    StudySnapshot,
)
from app.models.usuario import Usuario, RefreshToken
from app.models.audit_log import AuditLog

__all__ = [
    "Paciente",
    "Consulta",
    "ConsultaMastologia",
    "ConsultaCirugiaGeneral",
    "ConsultaGinecologiaObstetricia",
    "EstudioDICOM",
    "AdjuntoConsulta",
    "StudySnapshot",
    "Usuario",
    "RefreshToken",
    "AuditLog",
]
