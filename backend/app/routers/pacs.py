# ═══════════════════════════════════════════════════════════
# app/routers/pacs.py — Router de Imágenes DICOM / PACS
# HCE-MedPro v2.0
#
# Responsabilidades:
#   - Listar estudios de un paciente desde Orthanc PACS
#   - Asociar un estudio DICOM a una consulta del HCE (persiste en BD)
#   - Retornar URL de OHIF Viewer para revisión diagnóstica
#   - Endpoint de health-check de conectividad con Orthanc
#
# Seguridad:
#   - Todos los endpoints requieren JWT válido
#   - Solo médicos y arquitectos pueden asociar estudios
#   - Toda acción queda registrada en el AuditLog médico
# ═══════════════════════════════════════════════════════════
from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Optional
import base64
import hashlib
import io
import json
import uuid
import logging
from datetime import datetime, timezone

from app.database import get_db
from app.models.models import Consulta, EstudioDICOM, Paciente, StudySnapshot
from app.schemas.pacs import (
    AsociarEstudioRequest,
    EstudioDICOMResponse,
    PACSListResponse,
    PACSHashViewerResponse,
    StudySnapshotCreate,
    StudySnapshotResponse,
)
from app.services.orthanc_service import OrthancService
from app.services.audit_service import registrar_evento
from app.models.audit_log import AccionAudit
from app.utils.security import get_current_user, get_current_user_from_request, require_roles

ROLES_PACS_ESCRITURA = (
    "ARQUITECTO_SISTEMA",
    "MEDICO_MASTOLOGIA",
    "MEDICO_CIRUGIA",
    "MEDICO_GINECO_OBSTETRICIA",
)

router = APIRouter(prefix="/pacs", tags=["PACS / DICOM"])
logger = logging.getLogger(__name__)


# ── Dependencia de ciclo de vida del cliente HTTPX ──────────
async def get_orthanc() -> OrthancService:
    """
    Crea una instancia del servicio Orthanc por petición HTTP.
    Garantiza el cierre correcto del cliente HTTPX al finalizar.
    """
    svc = OrthancService()
    try:
        yield svc
    finally:
        await svc.cerrar_cliente()


# ── GET /pacs/health ─────────────────────────────────────────
@router.get(
    "/health",
    summary="Verificar conectividad con Orthanc PACS",
    tags=["PACS / DICOM"],
)
async def health_orthanc(
    orthanc: OrthancService = Depends(get_orthanc),
    usuario=Depends(get_current_user),
):
    """
    Verifica que el backend puede comunicarse con el servidor PACS Orthanc.
    Retorna la información del sistema Orthanc (versión, capacidades).

    - Requiere: cualquier usuario autenticado.
    """
    try:
        info = await orthanc.get_system_info()
        return {
            "estado": "conectado",
            "orthanc_version": info.get("Version"),
            "dicom_aet": info.get("DicomAet"),
            "storage_size": info.get("TotalDiskSizeMB"),
        }
    except Exception as exc:
        logger.error(f"[PACS] Error de conectividad con Orthanc: {exc}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="No se pudo conectar con el servidor PACS Orthanc. "
                   "Verifique que el contenedor esté activo.",
        )


# ── GET /pacs/estudios/{cedula} ──────────────────────────────
@router.get(
    "/estudios/{cedula}",
    response_model=PACSListResponse,
    summary="Listar estudios DICOM de un paciente",
)
async def listar_estudios_paciente(
    cedula: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
    orthanc: OrthancService = Depends(get_orthanc),
    usuario=Depends(get_current_user),
):
    """
    Consulta el PACS Orthanc y retorna todos los estudios DICOM
    asociados al PatientID (cédula de identidad) del paciente.

    **Ley de expediente único:** El PatientID de los archivos DICOM
    debe coincidir estrictamente con la cédula registrada en el HCE.

    - Requiere: usuario autenticado con rol médico o superior.
    """
    # Verificar que el paciente existe en el HCE
    result = await db.execute(
        select(Paciente).where(Paciente.cedula_identidad == cedula)
    )
    paciente = result.scalar_one_or_none()
    if not paciente:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No existe un paciente registrado con cédula: {cedula}",
        )

    # Buscar estudios en Orthanc por cédula (PatientID DICOM)
    estudios = await orthanc.search_studies_by_patient_id(cedula)

    # Auditar la consulta
    await registrar_evento(
        db=db,
        accion=AccionAudit.DICOM_CONSULTADO,
        recurso="dicom",
        usuario=usuario,
        id_recurso=str(paciente.id),
        request=request,
        metadatos={
            "cedula": cedula,
            "estudios_encontrados": len(estudios),
        },
    )
    await db.commit()

    return PACSListResponse(
        cedula=cedula,
        total_estudios=len(estudios),
        estudios=estudios,
    )


# ── POST /pacs/consultas/{id_consulta}/asociar ───────────────
@router.post(
    "/consultas/{id_consulta}/asociar",
    response_model=EstudioDICOMResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Asociar un estudio DICOM a una consulta del HCE",
)
async def asociar_estudio_a_consulta(
    id_consulta: uuid.UUID,
    datos: AsociarEstudioRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    orthanc: OrthancService = Depends(get_orthanc),
    usuario=Depends(require_roles(*ROLES_PACS_ESCRITURA)),
):
    """
    Asocia un estudio del PACS Orthanc a una consulta específica del HCE.
    Persiste el vínculo en la tabla `estudios_dicom` de PostgreSQL.

    **Flujo:**
    1. Verifica que la consulta existe en el HCE.
    2. Obtiene los metadatos del estudio desde Orthanc.
    3. Crea el registro en `estudios_dicom` con los metadatos del PACS.
    4. Registra la acción en el AuditLog médico.

    - Requiere: MEDICO_MASTOLOGIA, MEDICO_CIRUGIA o ARQUITECTO_SISTEMA.
    """
    # 1. Verificar que la consulta existe
    result = await db.execute(
        select(Consulta).where(Consulta.id == id_consulta)
    )
    consulta = result.scalar_one_or_none()
    if not consulta:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No se encontró la consulta con ID: {id_consulta}",
        )

    # 2. Verificar que el estudio no esté ya asociado a esta consulta
    result_dup = await db.execute(
        select(EstudioDICOM).where(
            EstudioDICOM.id_consulta == id_consulta,
            EstudioDICOM.orthanc_study_id == datos.orthanc_study_id,
        )
    )
    if result_dup.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Este estudio DICOM ya está asociado a esta consulta.",
        )

    # 3. Obtener metadatos del estudio en Orthanc
    try:
        estudio_pacs = await orthanc.get_study_details(datos.orthanc_study_id)
    except Exception as exc:
        logger.error(
            f"[PACS] No se pudo obtener el estudio {datos.orthanc_study_id} "
            f"de Orthanc: {exc}"
        )
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Estudio con ID '{datos.orthanc_study_id}' no encontrado en el PACS.",
        )

    # 4. Parsear fecha del estudio (formato DICOM: YYYYMMDD)
    fecha_estudio = None
    if estudio_pacs.get("study_date"):
        try:
            fecha_estudio = datetime.strptime(
                estudio_pacs["study_date"], "%Y%m%d"
            ).replace(tzinfo=timezone.utc)
        except ValueError:
            pass

    # 5. Persistir el vínculo en la base de datos
    nuevo_estudio = EstudioDICOM(
        id_consulta=id_consulta,
        orthanc_study_id=datos.orthanc_study_id,
        study_instance_uid=estudio_pacs.get("study_instance_uid", ""),
        modalidad=estudio_pacs.get("modalities"),
        descripcion_estudio=estudio_pacs.get("study_description"),
        fecha_estudio=fecha_estudio,
        notas=datos.notas,
    )
    db.add(nuevo_estudio)

    # 6. Auditoría médica obligatoria
    await registrar_evento(
        db=db,
        accion=AccionAudit.DICOM_ASOCIADO,
        recurso="dicom",
        usuario=usuario,
        id_recurso=str(id_consulta),
        request=request,
        metadatos={
            "orthanc_study_id": datos.orthanc_study_id,
            "study_instance_uid": estudio_pacs.get("study_instance_uid"),
            "modalidad": estudio_pacs.get("modalities"),
            "id_paciente": str(consulta.id_paciente),
        },
    )

    await db.commit()
    await db.refresh(nuevo_estudio)

    logger.info(
        f"[PACS] Estudio {datos.orthanc_study_id} asociado a consulta "
        f"{id_consulta} por {usuario.correo}"
    )

    return nuevo_estudio


# ── GET /pacs/estudios/{id_consulta}/asociados ───────────────
@router.get(
    "/consultas/{id_consulta}/estudios",
    response_model=list[EstudioDICOMResponse],
    summary="Listar estudios DICOM asociados a una consulta",
)
async def listar_estudios_de_consulta(
    id_consulta: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    usuario=Depends(get_current_user),
):
    """
    Retorna todos los estudios DICOM que han sido asociados a
    una consulta específica del HCE (desde la tabla `estudios_dicom`).

    - Requiere: usuario autenticado.
    """
    result = await db.execute(
        select(EstudioDICOM)
        .where(EstudioDICOM.id_consulta == id_consulta)
        .order_by(EstudioDICOM.created_at.desc())
    )
    estudios = result.scalars().all()
    return estudios


# ── GET /pacs/viewer/{orthanc_study_id} ──────────────────────
@router.get(
    "/viewer/{orthanc_study_id}",
    response_model=PACSHashViewerResponse,
    summary="Obtener URL del visor OHIF para un estudio",
)
async def obtener_url_visor_ohif(
    orthanc_study_id: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
    orthanc: OrthancService = Depends(get_orthanc),
    usuario=Depends(get_current_user),
):
    """
    Genera la URL del visor OHIF para visualizar un estudio DICOM
    directamente desde el navegador sin descargar las imágenes.

    El visor OHIF está configurado para consumir el endpoint DICOMweb
    de Orthanc a través de Nginx en la ruta `/pacs/`.

    - Requiere: usuario autenticado.
    """
    try:
        estudio = await orthanc.get_study_details(orthanc_study_id)
    except Exception as exc:
        logger.error(f"[PACS] Error al obtener estudio para visor: {exc}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Estudio '{orthanc_study_id}' no encontrado en el PACS.",
        )

    study_uid = estudio.get("study_instance_uid", "")
    ohif_url = await orthanc.get_ohif_viewer_url(study_uid)

    await registrar_evento(
        db=db,
        accion=AccionAudit.DICOM_CONSULTADO,
        recurso="dicom",
        usuario=usuario,
        id_recurso=orthanc_study_id,
        request=request,
        metadatos={"accion_detalle": "apertura_visor_ohif"},
    )
    await db.commit()

    return PACSHashViewerResponse(
        ohif_url=ohif_url,
        study_instance_uid=study_uid,
    )


# ── GET /pacs/viewer/comparar ────────────────────────────────
@router.get(
    "/viewer/comparar",
    summary="URL de OHIF para comparación histórica de estudios",
)
async def comparar_estudios_ohif(
    study_instance_uids: str,
    orthanc: OrthancService = Depends(get_orthanc),
    usuario=Depends(get_current_user),
):
    """
    Genera la URL del visor OHIF para comparar múltiples estudios
    en paralelo (evolución temporal de patologías).

    **Parámetro:** `study_instance_uids` — UIDs separados por coma.

    Ejemplo: `?study_instance_uids=1.2.3.4,1.2.3.5`

    - Requiere: usuario autenticado.
    """
    uids = [uid.strip() for uid in study_instance_uids.split(",") if uid.strip()]
    if not uids:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Debe proporcionar al menos un StudyInstanceUID.",
        )

    url = await orthanc.get_ohif_comparison_url(uids)
    return {
        "ohif_url": url,
        "study_instance_uids": uids,
        "total_estudios": len(uids),
    }


# ═══════════════════════════════════════════════════════════
# STUDY SNAPSHOTS — Captura congelada con Hash SHA-256
# ═══════════════════════════════════════════════════════════
def _snapshot_a_response(s: StudySnapshot) -> StudySnapshotResponse:
    return StudySnapshotResponse(
        id=s.id,
        id_consulta=s.id_consulta,
        id_estudio_dicom=s.id_estudio_dicom,
        orthanc_study_id=s.orthanc_study_id,
        study_instance_uid=s.study_instance_uid,
        orthanc_series_id=s.orthanc_series_id,
        orthanc_instance_id=s.orthanc_instance_id,
        etiqueta=s.etiqueta,
        notas=s.notas,
        metadatos_estudio=s.metadatos_estudio,
        mime_type=s.mime_type,
        tamano_bytes=s.tamano_bytes,
        tiene_imagen=bool(s.imagen_bin),
        checksum_sha256=s.checksum_sha256,
        activo=s.activo,
        created_at=s.created_at,
    )


@router.post(
    "/consultas/{id_consulta}/snapshots",
    response_model=StudySnapshotResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Guardar snapshot de estudio DICOM con hash SHA-256",
)
async def crear_study_snapshot(
    id_consulta: uuid.UUID,
    datos: StudySnapshotCreate,
    request: Request,
    db: AsyncSession = Depends(get_db),
    orthanc: OrthancService = Depends(get_orthanc),
    usuario=Depends(require_roles(*ROLES_PACS_ESCRITURA)),
):
    consulta = (await db.execute(select(Consulta).where(Consulta.id == id_consulta, Consulta.activa == True))).scalar_one_or_none()
    if not consulta:
        raise HTTPException(status_code=404, detail=f"Consulta {id_consulta} no encontrada o inactiva.")
    if consulta.informe_firmado:
        raise HTTPException(status_code=409, detail="La consulta está firmada. No se pueden agregar snapshots.")

    # Intentar enriquecer metadatos desde Orthanc (no bloqueante si Orthanc no tiene el estudio)
    metadatos: dict = dict(datos.metadatos_estudio or {})
    study_uid = datos.study_instance_uid
    try:
        detalle_pacs = await orthanc.get_study_details(datos.orthanc_study_id)
        study_uid = study_uid or detalle_pacs.get("study_instance_uid")
        for k, v in detalle_pacs.items():
            if k not in metadatos and v is not None:
                metadatos[k] = v
    except Exception as exc:
        logger.warning(f"[PACS] No se pudieron leer metadatos de Orthanc para snapshot ({datos.orthanc_study_id}): {exc}")

    imagen_bin: Optional[bytes] = None
    mime_type = (datos.mime_type or "image/png").lower()
    if datos.imagen_base64:
        try:
            raw_b64 = datos.imagen_base64.split(",", 1)[1] if "," in datos.imagen_base64 else datos.imagen_base64
            imagen_bin = base64.b64decode(raw_b64)
        except Exception:
            raise HTTPException(status_code=400, detail="imagen_base64 no es un base64 válido.")
    elif datos.orthanc_instance_id:
        try:
            imagen_bin = await orthanc.get_instance_thumbnail(datos.orthanc_instance_id, width=512)
            mime_type = "image/png"
        except Exception as exc:
            logger.warning(f"[PACS] No se pudo obtener preview de instancia {datos.orthanc_instance_id}: {exc}")

    # Calcular SHA-256 determinista: sobre el binario si existe, o sobre metadatos canónicos
    if imagen_bin:
        checksum = hashlib.sha256(imagen_bin).hexdigest()
        tamano = len(imagen_bin)
    else:
        canonico = json.dumps(
            {
                "id_consulta": str(id_consulta),
                "orthanc_study_id": datos.orthanc_study_id,
                "study_instance_uid": study_uid,
                "orthanc_series_id": datos.orthanc_series_id,
                "orthanc_instance_id": datos.orthanc_instance_id,
                "metadatos_estudio": metadatos,
            },
            sort_keys=True,
            ensure_ascii=False,
        ).encode("utf-8")
        checksum = hashlib.sha256(canonico).hexdigest()
        tamano = 0

    snapshot = StudySnapshot(
        id_consulta=id_consulta,
        id_estudio_dicom=datos.id_estudio_dicom,
        id_medico=usuario.id,
        orthanc_study_id=datos.orthanc_study_id,
        study_instance_uid=study_uid,
        orthanc_series_id=datos.orthanc_series_id,
        orthanc_instance_id=datos.orthanc_instance_id,
        etiqueta=datos.etiqueta,
        notas=datos.notas,
        metadatos_estudio=metadatos or None,
        imagen_bin=imagen_bin,
        mime_type=mime_type,
        tamano_bytes=tamano,
        checksum_sha256=checksum,
        activo=True,
    )
    db.add(snapshot)
    await db.flush()

    await registrar_evento(
        db=db,
        accion=AccionAudit.DICOM_ASOCIADO,
        recurso="dicom",
        usuario=usuario,
        id_recurso=str(snapshot.id),
        request=request,
        metadatos={
            "tipo": "study_snapshot",
            "id_consulta": str(id_consulta),
            "orthanc_study_id": datos.orthanc_study_id,
            "checksum_sha256": checksum,
            "tiene_imagen": bool(imagen_bin),
        },
    )
    await db.commit()
    await db.refresh(snapshot)
    return _snapshot_a_response(snapshot)


@router.get(
    "/consultas/{id_consulta}/snapshots",
    response_model=list[StudySnapshotResponse],
    summary="Listar study_snapshots activos de una consulta (sin binario)",
)
async def listar_study_snapshots(
    id_consulta: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    usuario=Depends(get_current_user),
):
    rows = (
        await db.execute(
            select(StudySnapshot)
            .where(StudySnapshot.id_consulta == id_consulta, StudySnapshot.activo == True)
            .order_by(StudySnapshot.created_at.desc())
        )
    ).scalars().all()
    return [_snapshot_a_response(s) for s in rows]


@router.get(
    "/snapshots/{id_snapshot}/preview",
    summary="Visualizar imagen de un study_snapshot inline",
)
async def preview_study_snapshot(
    id_snapshot: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    usuario=Depends(get_current_user_from_request),
):
    snap = (
        await db.execute(
            select(StudySnapshot).where(StudySnapshot.id == id_snapshot, StudySnapshot.activo == True)
        )
    ).scalar_one_or_none()
    if not snap or not snap.imagen_bin:
        raise HTTPException(status_code=404, detail="Snapshot o imagen no disponible.")
    return StreamingResponse(
        io.BytesIO(snap.imagen_bin),
        media_type=snap.mime_type,
        headers={"Content-Disposition": f'inline; filename="snapshot_{str(id_snapshot)[:8]}.png"'},
    )


@router.delete(
    "/snapshots/{id_snapshot}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar (soft delete) un study_snapshot",
)
async def eliminar_study_snapshot(
    id_snapshot: uuid.UUID,
    request: Request,
    db: AsyncSession = Depends(get_db),
    usuario=Depends(require_roles(*ROLES_PACS_ESCRITURA)),
):
    snap = (
        await db.execute(
            select(StudySnapshot).where(StudySnapshot.id == id_snapshot, StudySnapshot.activo == True)
        )
    ).scalar_one_or_none()
    if not snap:
        raise HTTPException(status_code=404, detail="Snapshot no encontrado.")
    firmado = (
        await db.execute(select(Consulta.informe_firmado).where(Consulta.id == snap.id_consulta))
    ).scalar()
    if firmado:
        raise HTTPException(status_code=409, detail="La consulta está firmada. No se puede eliminar el snapshot.")
    snap.activo = False
    await registrar_evento(
        db=db,
        accion=AccionAudit.ADJUNTO_ELIMINADO,
        recurso="dicom",
        usuario=usuario,
        id_recurso=str(id_snapshot),
        request=request,
        metadatos={"tipo": "study_snapshot", "id_consulta": str(snap.id_consulta)},
    )
    await db.commit()
    return None
