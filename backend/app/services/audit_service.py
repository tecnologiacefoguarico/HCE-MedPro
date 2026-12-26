# ═══════════════════════════════════════════════════════════
# app/services/audit_service.py — Servicio de Auditoría
# Helper centralizado para registrar eventos en la bitácora.
# ═══════════════════════════════════════════════════════════
from typing import Optional, Any
from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession
import logging

from app.models.audit_log import AuditLog, AccionAudit
from app.models.usuario import Usuario

logger = logging.getLogger("hce_audit")


async def registrar_evento(
    db: AsyncSession,
    accion: str,
    recurso: str,
    exitoso: bool = True,
    usuario: Optional[Usuario] = None,
    id_recurso: Optional[str] = None,
    request: Optional[Request] = None,
    mensaje_error: Optional[str] = None,
    metadatos: Optional[dict[str, Any]] = None,
) -> None:
    """
    Registra un evento en la bitácora de auditoría.

    IMPORTANTE: Esta función no hace commit — el commit lo maneja
    la sesión de la petición HTTP o el contexto de transacción.
    Si se necesita garantizar la persistencia incluso en caso de
    error de la petición principal, usar una sesión independiente.

    Args:
        db: Sesión async de SQLAlchemy
        accion: Constante de AccionAudit (ej: "LOGIN_OK")
        recurso: Tipo de recurso afectado (ej: "paciente")
        exitoso: Si la acción se completó correctamente
        usuario: Objeto Usuario (si está autenticado)
        id_recurso: UUID o identificador del recurso afectado
        request: Objeto Request de FastAPI para extraer IP y User-Agent
        mensaje_error: Descripción del error si exitoso=False
        metadatos: Diccionario JSON con contexto adicional
    """
    ip = None
    user_agent_str = None

    if request:
        # Soporta proxies reversos (X-Forwarded-For de Nginx)
        ip = (
            request.headers.get("X-Forwarded-For", "").split(",")[0].strip()
            or request.headers.get("X-Real-IP")
            or (request.client.host if request.client else None)
        )
        user_agent_str = request.headers.get("User-Agent", "")[:300]

    log_entry = AuditLog(
        id_usuario=usuario.id if usuario else None,
        nombre_usuario=usuario.nombre_completo if usuario else None,
        rol_usuario=usuario.rol if usuario else None,
        accion=accion,
        recurso=recurso,
        id_recurso=str(id_recurso) if id_recurso else None,
        ip_address=ip,
        user_agent=user_agent_str,
        exitoso=exitoso,
        mensaje_error=mensaje_error[:2000] if mensaje_error else None,
        metadatos=metadatos,
    )

    db.add(log_entry)

    # Log en consola también (para monitoreo en tiempo real)
    nivel = logger.info if exitoso else logger.warning
    nivel(
        f"[AUDIT] {accion} | "
        f"usuario={usuario.correo if usuario else 'anónimo'} | "
        f"recurso={recurso}/{id_recurso or '-'} | "
        f"ip={ip} | exitoso={exitoso}"
    )


async def registrar_evento_critico(
    db: AsyncSession,
    accion: str,
    recurso: str,
    usuario: Optional[Usuario] = None,
    id_recurso: Optional[str] = None,
    request: Optional[Request] = None,
    metadatos: Optional[dict[str, Any]] = None,
) -> None:
    """
    Registra eventos de alta criticidad (errores, bloqueos, accesos denegados).
    Usa logger.error para diferenciarlo en el sistema de logs.
    """
    ip = None
    if request:
        ip = (
            request.headers.get("X-Forwarded-For", "").split(",")[0].strip()
            or (request.client.host if request.client else None)
        )

    log_entry = AuditLog(
        id_usuario=usuario.id if usuario else None,
        nombre_usuario=usuario.nombre_completo if usuario else None,
        rol_usuario=usuario.rol if usuario else None,
        accion=accion,
        recurso=recurso,
        id_recurso=str(id_recurso) if id_recurso else None,
        ip_address=ip,
        user_agent=request.headers.get("User-Agent", "")[:300] if request else None,
        exitoso=False,
        metadatos=metadatos,
    )

    db.add(log_entry)

    logger.error(
        f"[AUDIT-CRITICO] {accion} | "
        f"usuario={usuario.correo if usuario else 'anónimo'} | "
        f"ip={ip}"
    )
