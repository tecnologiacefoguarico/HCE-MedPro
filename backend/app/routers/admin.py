# ═══════════════════════════════════════════════════════════
# app/routers/admin.py — Panel de Administración
# Gestión de usuarios y visualización de auditoría
# Solo accesible para ARQUITECTO_SISTEMA
# ═══════════════════════════════════════════════════════════
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, update
import logging

from app.database import get_db
from app.models.usuario import Usuario, RefreshToken, ROLES_VALIDOS
from app.models.audit_log import AuditLog, AccionAudit
from app.schemas.auth import (
    UsuarioCreate,
    UsuarioResponse,
    UsuarioUpdate,
    MensajeResponse,
)
from app.utils.security import get_current_user, require_roles, hash_password
from app.services.audit_service import registrar_evento

router = APIRouter(prefix="/admin", tags=["Administración"])
logger = logging.getLogger(__name__)


# ════════════════════════════════════════════════════════════════
# POST /admin/usuarios — Crear usuario
# ════════════════════════════════════════════════════════════════
@router.post(
    "/usuarios",
    response_model=UsuarioResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Crear usuario del sistema",
)
async def crear_usuario(
    datos: UsuarioCreate,
    request: Request,
    db: AsyncSession = Depends(get_db),
    admin: Usuario = Depends(require_roles("ARQUITECTO_SISTEMA")),
) -> UsuarioResponse:
    """Crea un nuevo usuario médico o administrativo. Solo ARQUITECTO_SISTEMA."""

    # Verificar unicidad de correo y cédula
    result_correo = await db.execute(
        select(Usuario).where(Usuario.correo == datos.correo.lower())
    )
    if result_correo.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Ya existe un usuario con el correo {datos.correo}",
        )

    result_cedula = await db.execute(
        select(Usuario).where(Usuario.cedula == datos.cedula.upper())
    )
    if result_cedula.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Ya existe un usuario con la cédula {datos.cedula}",
        )

    nuevo = Usuario(
        cedula=datos.cedula.strip().upper(),
        correo=datos.correo.strip().lower(),
        nombres=datos.nombres,
        apellidos=datos.apellidos,
        especialidad=datos.especialidad,
        registro_medico=datos.registro_medico,
        rol=datos.rol,
        password_hash=hash_password(datos.password),
    )
    db.add(nuevo)
    await db.flush()

    await registrar_evento(
        db=db,
        accion=AccionAudit.USUARIO_CREADO,
        recurso="usuario",
        exitoso=True,
        usuario=admin,
        id_recurso=str(nuevo.id),
        request=request,
        metadatos={"nuevo_correo": nuevo.correo, "rol": nuevo.rol},
    )

    logger.info(f"Usuario creado: {nuevo.correo} (rol={nuevo.rol}) por {admin.correo}")
    return UsuarioResponse.model_validate(nuevo)


# ════════════════════════════════════════════════════════════════
# GET /admin/usuarios — Listar usuarios
# ════════════════════════════════════════════════════════════════
@router.get(
    "/usuarios",
    response_model=list[UsuarioResponse],
    summary="Listar todos los usuarios",
)
async def listar_usuarios(
    activo: Optional[bool] = Query(None),
    rol: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db),
    admin: Usuario = Depends(require_roles("ARQUITECTO_SISTEMA")),
) -> list[UsuarioResponse]:
    query = select(Usuario)
    if activo is not None:
        query = query.where(Usuario.activo == activo)
    if rol and rol in ROLES_VALIDOS:
        query = query.where(Usuario.rol == rol)
    query = query.order_by(Usuario.apellidos, Usuario.nombres)

    result = await db.execute(query)
    usuarios = result.scalars().all()
    return [UsuarioResponse.model_validate(u) for u in usuarios]


# ════════════════════════════════════════════════════════════════
# PUT /admin/usuarios/{id} — Actualizar usuario
# ════════════════════════════════════════════════════════════════
@router.put(
    "/usuarios/{id_usuario}",
    response_model=UsuarioResponse,
    summary="Actualizar datos de un usuario",
)
async def actualizar_usuario(
    id_usuario: str,
    datos: UsuarioUpdate,
    request: Request,
    db: AsyncSession = Depends(get_db),
    admin: Usuario = Depends(require_roles("ARQUITECTO_SISTEMA")),
) -> UsuarioResponse:
    usuario = await _get_usuario_o_404(id_usuario, db)

    cambios = datos.model_dump(exclude_unset=True)
    for campo, valor in cambios.items():
        setattr(usuario, campo, valor)
    await db.flush()

    await registrar_evento(
        db=db,
        accion=AccionAudit.USUARIO_MODIFICADO,
        recurso="usuario",
        exitoso=True,
        usuario=admin,
        id_recurso=id_usuario,
        request=request,
        metadatos={"campos_modificados": list(cambios.keys())},
    )

    return UsuarioResponse.model_validate(usuario)


# ════════════════════════════════════════════════════════════════
# PATCH /admin/usuarios/{id}/desactivar
# ════════════════════════════════════════════════════════════════
@router.patch(
    "/usuarios/{id_usuario}/desactivar",
    response_model=MensajeResponse,
    summary="Desactivar usuario",
)
async def desactivar_usuario(
    id_usuario: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
    admin: Usuario = Depends(require_roles("ARQUITECTO_SISTEMA")),
) -> MensajeResponse:
    usuario = await _get_usuario_o_404(id_usuario, db)

    if str(usuario.id) == str(admin.id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No puede desactivar su propia cuenta.",
        )

    await db.execute(
        update(Usuario).where(Usuario.id == usuario.id).values(activo=False)
    )
    # Revocar todos sus refresh tokens
    await db.execute(
        update(RefreshToken)
        .where(RefreshToken.id_usuario == usuario.id)
        .values(revocado=True)
    )

    await registrar_evento(
        db=db,
        accion=AccionAudit.USUARIO_DESACTIVADO,
        recurso="usuario",
        exitoso=True,
        usuario=admin,
        id_recurso=id_usuario,
        request=request,
        metadatos={"correo_desactivado": usuario.correo},
    )

    logger.warning(f"Usuario desactivado: {usuario.correo} por {admin.correo}")
    return MensajeResponse(mensaje=f"Usuario {usuario.correo} desactivado correctamente.")


# ════════════════════════════════════════════════════════════════
# PATCH /admin/usuarios/{id}/desbloquear
# ════════════════════════════════════════════════════════════════
@router.patch(
    "/usuarios/{id_usuario}/desbloquear",
    response_model=MensajeResponse,
    summary="Desbloquear cuenta de usuario",
)
async def desbloquear_usuario(
    id_usuario: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
    admin: Usuario = Depends(require_roles("ARQUITECTO_SISTEMA")),
) -> MensajeResponse:
    usuario = await _get_usuario_o_404(id_usuario, db)

    await db.execute(
        update(Usuario).where(Usuario.id == usuario.id).values(
            bloqueado=False,
            bloqueado_hasta=None,
            intentos_fallidos=0,
        )
    )

    await registrar_evento(
        db=db,
        accion=AccionAudit.USUARIO_DESBLOQUEADO,
        recurso="usuario",
        exitoso=True,
        usuario=admin,
        id_recurso=id_usuario,
        request=request,
        metadatos={"correo_desbloqueado": usuario.correo},
    )

    logger.info(f"Usuario desbloqueado: {usuario.correo} por {admin.correo}")
    return MensajeResponse(mensaje=f"Cuenta de {usuario.correo} desbloqueada correctamente.")


# ════════════════════════════════════════════════════════════════
# GET /admin/audit-log — Bitácora de auditoría
# ════════════════════════════════════════════════════════════════
@router.get(
    "/audit-log",
    summary="Consultar bitácora de auditoría",
)
async def consultar_audit_log(
    pagina: int = Query(1, ge=1),
    por_pagina: int = Query(50, ge=10, le=200),
    accion: Optional[str] = Query(None),
    recurso: Optional[str] = Query(None),
    id_usuario: Optional[str] = Query(None),
    solo_errores: bool = Query(False),
    db: AsyncSession = Depends(get_db),
    admin: Usuario = Depends(require_roles("ARQUITECTO_SISTEMA")),
):
    query = select(AuditLog).order_by(AuditLog.timestamp.desc())

    if accion:
        query = query.where(AuditLog.accion == accion)
    if recurso:
        query = query.where(AuditLog.recurso == recurso)
    if id_usuario:
        query = query.where(AuditLog.id_usuario == id_usuario)
    if solo_errores:
        query = query.where(AuditLog.exitoso == False)

    count_q = select(func.count()).select_from(query.subquery())
    total = (await db.execute(count_q)).scalar()

    offset = (pagina - 1) * por_pagina
    result = await db.execute(query.offset(offset).limit(por_pagina))
    logs = result.scalars().all()

    return {
        "total": total,
        "pagina": pagina,
        "por_pagina": por_pagina,
        "registros": [
            {
                "id": str(log.id),
                "accion": log.accion,
                "recurso": log.recurso,
                "id_recurso": log.id_recurso,
                "nombre_usuario": log.nombre_usuario,
                "rol_usuario": log.rol_usuario,
                "ip_address": log.ip_address,
                "timestamp": log.timestamp.isoformat(),
                "exitoso": log.exitoso,
                "mensaje_error": log.mensaje_error,
                "metadatos": log.metadatos,
            }
            for log in logs
        ],
    }


# ── Helper ──────────────────────────────────────────────────────
async def _get_usuario_o_404(id_usuario: str, db: AsyncSession) -> Usuario:
    try:
        import uuid
        uid = uuid.UUID(id_usuario)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="ID de usuario inválido")

    result = await db.execute(select(Usuario).where(Usuario.id == uid))
    usuario = result.scalar_one_or_none()
    if not usuario:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No se encontró el usuario con ID {id_usuario}",
        )
    return usuario
