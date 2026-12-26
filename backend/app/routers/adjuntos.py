# ═══════════════════════════════════════════════════════════
# app/routers/adjuntos.py — Router de Adjuntos de Consulta
# HCE-MedPro v2.0
#
# Subsistema transversal a todas las especialidades.
# Permite adjuntar imágenes / imagenología / documentos a una consulta.
#
# Endpoints:
#   POST   /adjuntos/consultas/{id_consulta}          → subir adjunto (multipart)
#   GET    /adjuntos/consultas/{id_consulta}           → listar adjuntos (sin binario)
#   GET    /adjuntos/{id_adjunto}                      → descargar binario (attachment)
#   GET    /adjuntos/{id_adjunto}/preview              → visualizar inline
#   PATCH  /adjuntos/{id_adjunto}                      → actualizar metadatos
#   DELETE /adjuntos/{id_adjunto}                      → soft delete (activo=False)
#
# Seguridad:
#   - JWT obligatorio en todos los endpoints
#   - Subir / Patch / Delete requieren rol médico (MEDICO_* o ARQUITECTO_SISTEMA)
#   - Bloqueo en consultas firmadas (no se pueden añadir ni eliminar adjuntos)
#   - Auditoría médica: ADJUNTO_CREADO / ADJUNTO_DESCARGADO / ADJUNTO_ELIMINADO
# ═══════════════════════════════════════════════════════════
from fastapi import APIRouter, Depends, HTTPException, Request, UploadFile, File, Form, status
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from datetime import datetime, timezone
from typing import Optional
import uuid
import logging
import hashlib
import io

from app.database import get_db
from app.models.models import Consulta, AdjuntoConsulta
from app.config import settings
from app.schemas.adjunto import (
    AdjuntoUploadResponse,
    AdjuntoConsultaResponse,
    AdjuntoUpdateRequest,
)
from app.services.audit_service import registrar_evento
from app.models.audit_log import AccionAudit
from app.utils.security import get_current_user, get_current_user_from_request, require_roles

router = APIRouter(prefix="/adjuntos", tags=["Adjuntos de Consulta"])
logger = logging.getLogger(__name__)

# Roles autorizados para crear/modificar adjuntos
ROLES_ADJUNTOS = (
    "ARQUITECTO_SISTEMA",
    "MEDICO_MASTOLOGIA",
    "MEDICO_CIRUGIA",
    "MEDICO_GINECO_OBSTETRICIA",
)

CATEGORIAS_VALIDAS = {
    "imagenologia", "fotografia_clinica", "colposcopia",
    "ecografia", "radiografia", "documento",
    "firma_consentimiento", "laboratorio", "otro",
}


# ─────────────────────────────────────────────────────────────
# POST /adjuntos/consultas/{id_consulta}
# ─────────────────────────────────────────────────────────────
@router.post(
    "/consultas/{id_consulta}",
    response_model=AdjuntoUploadResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Subir un adjunto (imagen / imagenología) a una consulta",
)
async def subir_adjunto_consulta(
    id_consulta: uuid.UUID,
    request: Request,
    file: UploadFile = File(..., description="Archivo a adjuntar (PNG, JPEG, WebP, PDF, DICOM)"),
    categoria: str = Form(..., description="Categoría del adjunto"),
    descripcion: Optional[str] = Form(None, description="Descripción clínica del adjunto"),
    metadatos_cuadrante: Optional[str] = Form(None),
    metadatos_lateralidad: Optional[str] = Form(None),
    metadatos_hallazgo: Optional[str] = Form(None),
    metadatos_modalidad: Optional[str] = Form(None),
    db: AsyncSession = Depends(get_db),
    usuario=Depends(require_roles(*ROLES_ADJUNTOS)),
):
    """
    Sube un archivo adjunto a una consulta.

    **Validaciones:**
    1. La consulta debe existir y estar activa.
    2. La consulta NO debe tener `informe_firmado=True` (no se pueden
       añadir adjuntos a consultas ya firmadas — el registro es inmutable).
    3. El MIME debe estar en `ADJUNTOS_MIMES_PERMITIDOS`.
    4. El tamaño del archivo no debe exceder `ADJUNTOS_MAX_TAMANO_MB`.
    5. La consulta no debe tener ya `ADJUNTOS_MAX_POR_CONSULTA` adjuntos.
    6. Se calcula SHA-256 del archivo para integridad.

    - Requiere: MEDICO_MASTOLOGIA, MEDICO_CIRUGIA, MEDICO_GINECO_OBSTETRICIA o ARQUITECTO_SISTEMA.
    """
    # 1. Verificar que la consulta existe y está activa
    result = await db.execute(
        select(Consulta).where(
            Consulta.id == id_consulta,
            Consulta.activa == True,
        )
    )
    consulta = result.scalar_one_or_none()
    if not consulta:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Consulta con ID {id_consulta} no encontrada o inactiva.",
        )

    # 2. Bloquear si la consulta ya está firmada
    if consulta.informe_firmado:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="La consulta ya tiene un informe firmado. "
                   "No se pueden añadir adjuntos a un registro inmutable.",
        )

    # 3. Validar categoría
    categoria = categoria.strip().lower()
    if categoria not in CATEGORIAS_VALIDAS:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Categoría inválida: '{categoria}'. Categorías válidas: {', '.join(sorted(CATEGORIAS_VALIDAS))}.",
        )

    # 4. Validar que no se exceda el límite de adjuntos por consulta
    result_count = await db.execute(
        select(func.count(AdjuntoConsulta.id)).where(
            AdjuntoConsulta.id_consulta == id_consulta,
            AdjuntoConsulta.activo == True,
        )
    )
    count_adjuntos = result_count.scalar() or 0
    if count_adjuntos >= settings.ADJUNTOS_MAX_POR_CONSULTA:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                f"La consulta ya tiene {count_adjuntos} adjuntos activos. "
                f"El máximo permitido es {settings.ADJUNTOS_MAX_POR_CONSULTA}."
            ),
        )

    # 5. Leer el archivo y validar MIME + tamaño
    contenido = await file.read()
    tamano_bytes = len(contenido)
    max_bytes = settings.ADJUNTOS_MAX_TAMANO_MB * 1024 * 1024

    if tamano_bytes == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El archivo está vacío.",
        )
    if tamano_bytes > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=(
                f"El archivo excede el tamaño máximo permitido "
                f"({settings.ADJUNTOS_MAX_TAMANO_MB} MB). Tamaño recibido: "
                f"{tamano_bytes} bytes."
            ),
        )

    mime = (file.content_type or "").lower()
    if mime not in settings.ADJUNTOS_MIMES_PERMITIDOS:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=(
                f"Tipo MIME no soportado: '{mime}'. "
                f"Tipos permitidos: {', '.join(settings.ADJUNTOS_MIMES_PERMITIDOS)}."
            ),
        )

    # 6. Calcular SHA-256
    checksum = hashlib.sha256(contenido).hexdigest()

    # 7. Construir metadatos_clinicos si alguno vino opcional
    metadatos_clinicos = None
    if any([metadatos_cuadrante, metadatos_lateralidad,
            metadatos_hallazgo, metadatos_modalidad]):
        metadatos_clinicos = {
            k: v for k, v in {
                "cuadrante": metadatos_cuadrante,
                "lateralidad": metadatos_lateralidad,
                "hallazgo": metadatos_hallazgo,
                "modalidad": metadatos_modalidad,
            }.items() if v is not None
        }

    # 8. Crear el adjunto
    nuevo_adjunto = AdjuntoConsulta(
        id_consulta=id_consulta,
        id_medico=usuario.id,
        nombre_original=file.filename or "sin_nombre",
        mime_type=mime,
        categoria=categoria,
        descripcion=descripcion,
        archivo_bin=contenido,
        tamano_bytes=tamano_bytes,
        checksum_sha256=checksum,
        metadatos_clinicos=metadatos_clinicos,
        activo=True,
    )
    db.add(nuevo_adjunto)

    # 9. Auditoría
    await registrar_evento(
        db=db,
        accion=AccionAudit.ADJUNTO_CREADO,
        recurso="adjunto",
        usuario=usuario,
        id_recurso=str(nuevo_adjunto.id),
        request=request,
        metadatos={
            "id_consulta": str(id_consulta),
            "nombre_original": nuevo_adjunto.nombre_original,
            "mime_type": mime,
            "categoria": categoria,
            "tamano_bytes": tamano_bytes,
            "checksum_sha256": checksum,
        },
    )

    await db.commit()
    await db.refresh(nuevo_adjunto)

    logger.info(
        f"[ADJUNTOS] Adjunto {nuevo_adjunto.id} ({categoria}, {mime}, "
        f"{tamano_bytes}B) subido a consulta {id_consulta} por {usuario.correo}"
    )

    return AdjuntoUploadResponse(
        id=nuevo_adjunto.id,
        id_consulta=nuevo_adjunto.id_consulta,
        nombre_original=nuevo_adjunto.nombre_original,
        mime_type=nuevo_adjunto.mime_type,
        categoria=nuevo_adjunto.categoria,
        tamano_bytes=nuevo_adjunto.tamano_bytes,
        descripcion=nuevo_adjunto.descripcion,
        metadatos_clinicos=nuevo_adjunto.metadatos_clinicos,
        checksum_sha256=nuevo_adjunto.checksum_sha256,
        creado_por=usuario.nombre_completo,
        created_at=nuevo_adjunto.created_at,
    )


# ─────────────────────────────────────────────────────────────
# GET /adjuntos/consultas/{id_consulta}
# ─────────────────────────────────────────────────────────────
@router.get(
    "/consultas/{id_consulta}",
    response_model=list[AdjuntoConsultaResponse],
    summary="Listar adjuntos de una consulta (sin binario)",
)
async def listar_adjuntos_consulta(
    id_consulta: uuid.UUID,
    incluir_inactivos: bool = False,
    db: AsyncSession = Depends(get_db),
    usuario=Depends(get_current_user),
):
    """
    Retorna los metadatos de todos los adjuntos de una consulta.
    Nunca retorna el binario — para descargar usar GET /adjuntos/{id}.

    - Requiere: cualquier usuario autenticado.
    """
    query = select(
        AdjuntoConsulta.id,
        AdjuntoConsulta.id_consulta,
        AdjuntoConsulta.nombre_original,
        AdjuntoConsulta.mime_type,
        AdjuntoConsulta.categoria,
        AdjuntoConsulta.descripcion,
        AdjuntoConsulta.metadatos_clinicos,
        AdjuntoConsulta.tamano_bytes,
        AdjuntoConsulta.checksum_sha256,
        AdjuntoConsulta.activo,
        AdjuntoConsulta.created_at,
        AdjuntoConsulta.id_medico,
    ).where(AdjuntoConsulta.id_consulta == id_consulta)

    if not incluir_inactivos:
        query = query.where(AdjuntoConsulta.activo == True)

    query = query.order_by(AdjuntoConsulta.created_at.desc())

    result = await db.execute(query)
    filas = result.all()

    respuestas = []
    for f in filas:
        respuestas.append(AdjuntoConsultaResponse(
            id=f.id,
            id_consulta=f.id_consulta,
            nombre_original=f.nombre_original,
            mime_type=f.mime_type,
            categoria=f.categoria,
            descripcion=f.descripcion,
            metadatos_clinicos=f.metadatos_clinicos,
            tamano_bytes=f.tamano_bytes,
            checksum_sha256=f.checksum_sha256,
            activo=f.activo,
            creado_por=None,  # No cargamos JOIN a usuarios para esta lista
            created_at=f.created_at,
        ))

    return respuestas


# ─────────────────────────────────────────────────────────────
# GET /adjuntos/{id_adjunto}
# ─────────────────────────────────────────────────────────────
@router.get(
    "/{id_adjunto}",
    summary="Descargar binario del adjunto (Content-Disposition: attachment)",
)
async def descargar_adjunto(
    id_adjunto: uuid.UUID,
    request: Request,
    db: AsyncSession = Depends(get_db),
    usuario=Depends(get_current_user_from_request),
):
    """
    Descarga el binario del adjunto forzando la descarga en el navegador
    (`Content-Disposition: attachment; filename="..."`).

    - Requiere: cualquier usuario autenticado (se audita la descarga).
    """
    result = await db.execute(
        select(AdjuntoConsulta).where(AdjuntoConsulta.id == id_adjunto)
    )
    adjunto = result.scalar_one_or_none()
    if not adjunto or not adjunto.activo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Adjunto con ID {id_adjunto} no encontrado (o fue eliminado).",
        )

    # Auditoría de descarga
    await registrar_evento(
        db=db,
        accion=AccionAudit.ADJUNTO_DESCARGADO,
        recurso="adjunto",
        usuario=usuario,
        id_recurso=str(id_adjunto),
        request=request,
        metadatos={
            "id_consulta": str(adjunto.id_consulta),
            "mime_type": adjunto.mime_type,
        },
    )
    await db.commit()

    return StreamingResponse(
        io.BytesIO(adjunto.archivo_bin),
        media_type=adjunto.mime_type,
        headers={
            "Content-Disposition": f'attachment; filename="{adjunto.nombre_original}"',
        },
    )


# ─────────────────────────────────────────────────────────────
# GET /adjuntos/{id_adjunto}/preview
# ─────────────────────────────────────────────────────────────
@router.get(
    "/{id_adjunto}/preview",
    summary="Visualizar adjunto inline (sin forzar descarga)",
)
async def preview_adjunto(
    id_adjunto: uuid.UUID,
    request: Request,
    db: AsyncSession = Depends(get_db),
    usuario=Depends(get_current_user_from_request),
):
    """
    Retorna el binario del adjunto pero con `Content-Disposition: inline`
    para visualizarlo en el navegador (imagen PDF, etc.).

    - Requiere: cualquier usuario autenticado.
    """
    result = await db.execute(
        select(AdjuntoConsulta).where(AdjuntoConsulta.id == id_adjunto)
    )
    adjunto = result.scalar_one_or_none()
    if not adjunto or not adjunto.activo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Adjunto con ID {id_adjunto} no encontrado (o fue eliminado).",
        )

    return StreamingResponse(
        io.BytesIO(adjunto.archivo_bin),
        media_type=adjunto.mime_type,
        headers={
            "Content-Disposition": f'inline; filename="{adjunto.nombre_original}"',
        },
    )


# ─────────────────────────────────────────────────────────────
# PATCH /adjuntos/{id_adjunto}
# ─────────────────────────────────────────────────────────────
@router.patch(
    "/{id_adjunto}",
    response_model=AdjuntoConsultaResponse,
    summary="Actualizar metadatos del adjunto (descripcion, categoria, metadatos_clinicos)",
)
async def actualizar_adjunto(
    id_adjunto: uuid.UUID,
    datos: AdjuntoUpdateRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    usuario=Depends(require_roles(*ROLES_ADJUNTOS)),
):
    """
    Actualiza solo los metadatos del adjunto (descripcion, categoria o
    metadatos_clinicos). No permite reemplazar el binario.

    - Requiere: MEDICO_MASTOLOGIA, MEDICO_CIRUGIA, MEDICO_GINECO_OBSTETRICIA o ARQUITECTO_SISTEMA.
    """
    result = await db.execute(
        select(AdjuntoConsulta).where(AdjuntoConsulta.id == id_adjunto)
    )
    adjunto = result.scalar_one_or_none()
    if not adjunto or not adjunto.activo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Adjunto con ID {id_adjunto} no encontrado (o fue eliminado).",
        )

    # Verificar que la consulta asociada NO esté firmada
    result_cons = await db.execute(
        select(Consulta.informe_firmado).where(Consulta.id == adjunto.id_consulta)
    )
    firmado = result_cons.scalar()
    if firmado:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="La consulta asociada tiene un informe firmado. "
                   "No se pueden modificar los adjuntos de un registro inmutable.",
        )

    # Actualizar campos
    if datos.descripcion is not None:
        adjunto.descripcion = datos.descripcion
    if datos.categoria is not None:
        cat = datos.categoria.strip().lower()
        if cat not in CATEGORIAS_VALIDAS:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Categoría inválida: '{cat}'.",
            )
        adjunto.categoria = cat
    if datos.metadatos_clinicos is not None:
        adjunto.metadatos_clinicos = datos.metadatos_clinicos.model_dump(exclude_none=True)

    await registrar_evento(
        db=db,
        accion=AccionAudit.CONSULTA_ACTUALIZADA,
        recurso="adjunto",
        usuario=usuario,
        id_recurso=str(id_adjunto),
        request=request,
        metadatos={
            "id_consulta": str(adjunto.id_consulta),
            "campos_actualizados": list(datos.model_dump(exclude_none=True).keys()),
        },
    )

    await db.commit()
    await db.refresh(adjunto)

    return AdjuntoConsultaResponse(
        id=adjunto.id,
        id_consulta=adjunto.id_consulta,
        nombre_original=adjunto.nombre_original,
        mime_type=adjunto.mime_type,
        categoria=adjunto.categoria,
        descripcion=adjunto.descripcion,
        metadatos_clinicos=adjunto.metadatos_clinicos,
        tamano_bytes=adjunto.tamano_bytes,
        checksum_sha256=adjunto.checksum_sha256,
        activo=adjunto.activo,
        creado_por=usuario.nombre_completo,
        created_at=adjunto.created_at,
    )


# ─────────────────────────────────────────────────────────────
# DELETE /adjuntos/{id_adjunto}
# ─────────────────────────────────────────────────────────────
@router.delete(
    "/{id_adjunto}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar (soft delete) un adjunto de consulta",
)
async def eliminar_adjunto(
    id_adjunto: uuid.UUID,
    request: Request,
    db: AsyncSession = Depends(get_db),
    usuario=Depends(require_roles(*ROLES_ADJUNTOS)),
):
    """
    Realiza un **soft delete** del adjunto (marca `activo=False`). 
    El archivo no se elimina físicamente — normativa de retención médica.

    **Bloqueado en consultas firmadas.**

    - Requiere: MEDICO_MASTOLOGIA, MEDICO_CIRUGIA, MEDICO_GINECO_OBSTETRICIA o ARQUITECTO_SISTEMA.
    """
    result = await db.execute(
        select(AdjuntoConsulta).where(AdjuntoConsulta.id == id_adjunto)
    )
    adjunto = result.scalar_one_or_none()
    if not adjunto or not adjunto.activo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Adjunto con ID {id_adjunto} no encontrado (o ya fue eliminado).",
        )

    # Verificar que la consulta NO esté firmada
    result_cons = await db.execute(
        select(Consulta.informe_firmado).where(Consulta.id == adjunto.id_consulta)
    )
    firmado = result_cons.scalar()
    if firmado:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="La consulta asociada tiene un informe firmado. "
                   "No se pueden eliminar adjuntos de un registro inmutable.",
        )

    # Soft delete
    adjunto.activo = False

    await registrar_evento(
        db=db,
        accion=AccionAudit.ADJUNTO_ELIMINADO,
        recurso="adjunto",
        usuario=usuario,
        id_recurso=str(id_adjunto),
        request=request,
        metadatos={
            "id_consulta": str(adjunto.id_consulta),
            "nombre_original": adjunto.nombre_original,
            "categoria": adjunto.categoria,
        },
    )

    await db.commit()

    logger.info(
        f"[ADJUNTOS] Adjunto {id_adjunto} eliminado (soft) por {usuario.correo}"
    )

    return None
