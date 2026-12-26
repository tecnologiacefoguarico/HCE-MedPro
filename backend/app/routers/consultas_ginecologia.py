# ═══════════════════════════════════════════════════════════
# app/routers/consultas_ginecologia.py — Router de Ginecología y Obstetricia
# HCE-MedPro v2.0
#
# Ley del Expediente Único (3 capas):
#   POST /   → crea Consulta base + ConsultaGinecologiaObstetricia (atómico)
#   GET  /{id} → retorna JOIN de ambas capas
#   PUT  /{id} → actualiza datos de especialización
#   POST /{id}/firmar → firma irreversible del informe
#   GET  /paciente/{id_paciente} → historial del paciente
#
# Seguridad:
#   - JWT obligatorio en todos los endpoints
#   - Solo MEDICO_GINECO_OBSTETRICIA y ARQUITECTO_SISTEMA modifican
#   - Auditoría médica de toda acción
#
# Formato de referencia: docs/HCGinecologia y Obstetricia.md
# ═══════════════════════════════════════════════════════════
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime, timezone
import uuid
import logging

from app.database import get_db
from app.models.models import Consulta, ConsultaGinecologiaObstetricia, Paciente
from app.schemas.consulta import (
    ConsultaGinecologiaCreate,
    ConsultaGinecologiaUpdate,
    ConsultaGinecologiaResponse,
    FirmarInformeRequest,
    InformeFirmadoResponse,
)
from app.services.audit_service import registrar_evento
from app.models.audit_log import AccionAudit
from app.utils.security import get_current_user, require_roles

router = APIRouter(prefix="/consultas/ginecologia", tags=["Ginecología y Obstetricia"])
logger = logging.getLogger(__name__)

# Roles autorizados para crear y modificar consultas de Ginecología y Obstetricia
ROLES_GINECO = ("MEDICO_GINECO_OBSTETRICIA", "ARQUITECTO_SISTEMA")


# ─────────────────────────────────────────────────────────────
# Función auxiliar: construir la respuesta unificada (JOIN 3 capas)
# ─────────────────────────────────────────────────────────────
def _build_ginecologia_response(
    consulta: Consulta,
    detalle: ConsultaGinecologiaObstetricia,
) -> ConsultaGinecologiaResponse:
    """
    Une los datos de la capa base (Consulta) con la capa de especialización
    (ConsultaGinecologiaObstetricia) para construir la respuesta JSON unificada.
    El frontend siempre recibe un único objeto coherente.
    """
    data = {
        # Capa base
        "id": consulta.id,
        "id_paciente": consulta.id_paciente,
        "id_medico": consulta.id_medico,
        "fecha_consulta": consulta.fecha_consulta,
        "especialidad": consulta.especialidad,
        "tipo_consulta": consulta.tipo_consulta,
        "motivo_consulta": consulta.motivo_consulta,
        "informe_generado": consulta.informe_generado,
        "informe_firmado": consulta.informe_firmado,
        "activa": consulta.activa,
        "created_at": consulta.created_at,
        "updated_at": consulta.updated_at,
        # Capa especialización
        "id_detalle_ginecologia": detalle.id,
        "enfermedad_actual": detalle.enfermedad_actual,
        "antecedentes_personales": detalle.antecedentes_personales,
        "preferencia_abordaje_quirurgico": detalle.preferencia_abordaje_quirurgico,
        "hl7_fhir_compatible": detalle.hl7_fhir_compatible,
        "gesta": detalle.gesta,
        "para": detalle.para,
        "abortos": detalle.abortos,
        "cesareas": detalle.cesareas,
        "hijos_vivos": detalle.hijos_vivos,
        "menarquia": detalle.menarquia,
        "ciclos_menstruales": detalle.ciclos_menstruales,
        "fum": detalle.fum,
        "metodo_anticonceptivo": detalle.metodo_anticonceptivo,
        "anticonceptivo_detalle": detalle.anticonceptivo_detalle,
        "vacunacion_vph": detalle.vacunacion_vph,
        "dosis_vph": detalle.dosis_vph,
        "citologia_vph_fecha": detalle.citologia_vph_fecha,
        "citologia_vph_hallazgo": detalle.citologia_vph_hallazgo,
        "salud_sexual": detalle.salud_sexual,
        "pa_sistolica": detalle.pa_sistolica,
        "pa_diastolica": detalle.pa_diastolica,
        "frecuencia_cardiaca": detalle.frecuencia_cardiaca,
        "peso_kg": detalle.peso_kg,
        "talla_cm": detalle.talla_cm,
        "imc": detalle.imc,
        "estado_general": detalle.estado_general,
        "examen_mamario": detalle.examen_mamario,
        "examen_pelvico": detalle.examen_pelvico,
        "ecografia": detalle.ecografia,
        "estudios_complementarios": getattr(detalle, "estudios_complementarios", None) or detalle.ecografia,
        "orads_mr_score": detalle.orads_mr_score,
        "figo_invasion_miometrial": detalle.figo_invasion_miometrial,
        "figo_invasion_estromal_cervical": detalle.figo_invasion_estromal_cervical,
        "compatible_dicom": detalle.compatible_dicom,
        "endometriosis": detalle.endometriosis,
        "notas_dictado": detalle.notas_dictado,
        "transcripcion_ia": detalle.transcripcion_ia,
        "diagnosticos": detalle.diagnosticos,
        "plan_manejo": detalle.plan_manejo,
        "medicamentos": detalle.medicamentos,
        "estudios_solicitados": detalle.estudios_solicitados,
        "prevencion": detalle.prevencion,
        "proxima_cita_dias": detalle.proxima_cita_dias,
    }
    return ConsultaGinecologiaResponse(**data)


# ─────────────────────────────────────────────────────────────
# POST /consultas/ginecologia/
# ─────────────────────────────────────────────────────────────
@router.post(
    "/",
    response_model=ConsultaGinecologiaResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Crear nueva consulta de Ginecología y Obstetricia",
)
async def crear_consulta_ginecologia(
    datos: ConsultaGinecologiaCreate,
    request: Request,
    db: AsyncSession = Depends(get_db),
    usuario=Depends(require_roles(*ROLES_GINECO)),
):
    """
    Crea una consulta de Ginecología y Obstetricia siguiendo la Ley del Expediente Único.

    **Flujo atómico (transacción única):**
    1. Verifica que el paciente existe y está activo.
    2. Crea el registro en la tabla `consultas` (Capa 2).
    3. Crea el registro en `consultas_ginecologia_obstetricia` (Capa 3).
    4. Registra el evento en el AuditLog médico.

    - Requiere: MEDICO_GINECO_OBSTETRICIA o ARQUITECTO_SISTEMA.
    """
    # 1. Verificar que el paciente existe y está activo
    result = await db.execute(
        select(Paciente).where(
            Paciente.id == datos.id_paciente,
            Paciente.activo == True,
        )
    )
    paciente = result.scalar_one_or_none()
    if not paciente:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Paciente con ID {datos.id_paciente} no encontrado o inactivo.",
        )

    # 2. Crear consulta base (Capa 2)
    consulta_base = Consulta(
        id_paciente=datos.id_paciente,
        id_medico=usuario.id,
        fecha_consulta=datos.fecha_consulta,
        especialidad="Ginecología y Obstetricia",
        tipo_consulta=datos.tipo_consulta,
        motivo_consulta=datos.motivo_consulta,
        informe_firmado=False,
        activa=True,
    )
    db.add(consulta_base)
    await db.flush()  # Obtener ID antes del commit

    # 3. Crear detalle de Ginecología (Capa 3)
    detalle = ConsultaGinecologiaObstetricia(
        id_consulta=consulta_base.id,
        enfermedad_actual=datos.enfermedad_actual,
        antecedentes_personales=datos.antecedentes_personales,
        preferencia_abordaje_quirurgico=datos.preferencia_abordaje_quirurgico,
        hl7_fhir_compatible=datos.hl7_fhir_compatible,
        gesta=datos.gesta,
        para=datos.para,
        abortos=datos.abortos,
        cesareas=datos.cesareas,
        hijos_vivos=datos.hijos_vivos,
        menarquia=datos.menarquia,
        ciclos_menstruales=datos.ciclos_menstruales,
        fum=datos.fum,
        metodo_anticonceptivo=datos.metodo_anticonceptivo,
        anticonceptivo_detalle=datos.anticonceptivo_detalle,
        vacunacion_vph=datos.vacunacion_vph,
        dosis_vph=datos.dosis_vph,
        citologia_vph_fecha=datos.citologia_vph_fecha,
        citologia_vph_hallazgo=datos.citologia_vph_hallazgo,
        salud_sexual=datos.salud_sexual,
        pa_sistolica=datos.pa_sistolica,
        pa_diastolica=datos.pa_diastolica,
        frecuencia_cardiaca=datos.frecuencia_cardiaca,
        peso_kg=datos.peso_kg,
        talla_cm=datos.talla_cm,
        estado_general=datos.estado_general,
        examen_mamario=datos.examen_mamario,
        examen_pelvico=datos.examen_pelvico,
        ecografia=datos.ecografia or datos.estudios_complementarios,
        estudios_complementarios=datos.estudios_complementarios or datos.ecografia,
        orads_mr_score=datos.orads_mr_score,
        figo_invasion_miometrial=datos.figo_invasion_miometrial,
        figo_invasion_estromal_cervical=datos.figo_invasion_estromal_cervical,
        compatible_dicom=datos.compatible_dicom,
        endometriosis=datos.endometriosis,
        diagnosticos=[d.model_dump() for d in datos.diagnosticos] if datos.diagnosticos else None,
        plan_manejo=datos.plan_manejo,
        medicamentos=[m.model_dump() for m in datos.medicamentos] if datos.medicamentos else None,
        estudios_solicitados=[e.model_dump() for e in datos.estudios_solicitados] if datos.estudios_solicitados else None,
        prevencion=datos.prevencion,
        proxima_cita_dias=datos.proxima_cita_dias,
    )
    db.add(detalle)

    # 4. AuditLog médico obligatorio
    await registrar_evento(
        db=db,
        accion=AccionAudit.CONSULTA_CREADA,
        recurso="ginecologia_obstetricia",
        usuario=usuario,
        id_recurso=str(consulta_base.id),
        request=request,
        metadatos={
            "id_paciente": str(datos.id_paciente),
            "tipo_consulta": datos.tipo_consulta,
            "orads_mr_score": datos.orads_mr_score,
            "figo_miometrial": datos.figo_invasion_miometrial,
            "gesta": datos.gesta,
            "para": datos.para,
        },
    )

    await db.commit()
    await db.refresh(consulta_base)
    await db.refresh(detalle)

    logger.info(
        f"[GINECOLOGÍA] Consulta {consulta_base.id} creada para paciente "
        f"{paciente.nombre_completo} por {usuario.correo}"
    )

    return _build_ginecologia_response(consulta_base, detalle)


# ─────────────────────────────────────────────────────────────
# GET /consultas/ginecologia/{id_consulta}
# ─────────────────────────────────────────────────────────────
@router.get(
    "/{id_consulta}",
    response_model=ConsultaGinecologiaResponse,
    summary="Obtener consulta de Ginecología y Obstetricia por ID",
)
async def obtener_consulta_ginecologia(
    id_consulta: uuid.UUID,
    request: Request,
    db: AsyncSession = Depends(get_db),
    usuario=Depends(get_current_user),
):
    """
    Retorna la consulta de Ginecología y Obstetricia completa (JOIN de 3 capas).

    **Respuesta unificada:** Capa base (Consulta) + Capa especialización (Ginecología).

    - Requiere: cualquier usuario autenticado.
    """
    # Obtener consulta base
    result = await db.execute(
        select(Consulta).where(
            Consulta.id == id_consulta,
            Consulta.especialidad == "Ginecología y Obstetricia",
            Consulta.activa == True,
        )
    )
    consulta = result.scalar_one_or_none()
    if not consulta:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Consulta de Ginecología y Obstetricia con ID {id_consulta} no encontrada.",
        )

    # Obtener detalle de Ginecología
    result_det = await db.execute(
        select(ConsultaGinecologiaObstetricia).where(
            ConsultaGinecologiaObstetricia.id_consulta == id_consulta
        )
    )
    detalle = result_det.scalar_one_or_none()
    if not detalle:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="La consulta existe pero no tiene datos de Ginecología y Obstetricia asociados.",
        )

    await registrar_evento(
        db=db,
        accion=AccionAudit.PACIENTE_CONSULTADO,
        recurso="ginecologia_obstetricia",
        usuario=usuario,
        id_recurso=str(id_consulta),
        request=request,
    )
    await db.commit()

    return _build_ginecologia_response(consulta, detalle)


# ─────────────────────────────────────────────────────────────
# PUT /consultas/ginecologia/{id_consulta}
# ─────────────────────────────────────────────────────────────
@router.put(
    "/{id_consulta}",
    response_model=ConsultaGinecologiaResponse,
    summary="Actualizar consulta de Ginecología y Obstetricia",
)
async def actualizar_consulta_ginecologia(
    id_consulta: uuid.UUID,
    datos: ConsultaGinecologiaUpdate,
    request: Request,
    db: AsyncSession = Depends(get_db),
    usuario=Depends(require_roles(*ROLES_GINECO)),
):
    """
    Actualiza los datos de una consulta de Ginecología y Obstetricia existente.
    Solo actualiza los campos enviados (PATCH semántico).

    **Restricción:** No se puede actualizar una consulta con informe firmado.

    - Requiere: MEDICO_GINECO_OBSTETRICIA o ARQUITECTO_SISTEMA.
    """
    # Obtener consulta base
    result = await db.execute(
        select(Consulta).where(
            Consulta.id == id_consulta,
            Consulta.especialidad == "Ginecología y Obstetricia",
        )
    )
    consulta = result.scalar_one_or_none()
    if not consulta:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Consulta de Ginecología y Obstetricia {id_consulta} no encontrada.",
        )

    # Bloquear edición si el informe ya fue firmado
    if consulta.informe_firmado:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Esta consulta ya tiene un informe firmado. "
                   "No se puede modificar una vez firmada.",
        )

    # Obtener detalle de Ginecología
    result_det = await db.execute(
        select(ConsultaGinecologiaObstetricia).where(
            ConsultaGinecologiaObstetricia.id_consulta == id_consulta
        )
    )
    detalle = result_det.scalar_one_or_none()
    if not detalle:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No se encontraron datos de Ginecología y Obstetricia para esta consulta.",
        )

    # Actualizar capa base si corresponde
    campos_base = {"motivo_consulta", "tipo_consulta"}
    for campo in campos_base:
        valor = getattr(datos, campo, None)
        if valor is not None:
            setattr(consulta, campo, valor)

    # Actualizar capa de especialización (solo campos no nulos)
    campos_detalle = datos.model_dump(exclude_none=True, exclude=campos_base)
    for campo, valor in campos_detalle.items():
        # Serializar listas de objetos Pydantic a dict
        if campo in ("diagnosticos", "medicamentos", "estudios_solicitados") and valor:
            valor = [v.model_dump() if hasattr(v, "model_dump") else v for v in valor]
        setattr(detalle, campo, valor)

    await registrar_evento(
        db=db,
        accion=AccionAudit.CONSULTA_ACTUALIZADA,
        recurso="ginecologia_obstetricia",
        usuario=usuario,
        id_recurso=str(id_consulta),
        request=request,
        metadatos={"campos_actualizados": list(campos_detalle.keys())},
    )

    await db.commit()
    await db.refresh(consulta)
    await db.refresh(detalle)

    return _build_ginecologia_response(consulta, detalle)


# ─────────────────────────────────────────────────────────────
# POST /consultas/ginecologia/{id_consulta}/firmar
# ─────────────────────────────────────────────────────────────
@router.post(
    "/{id_consulta}/firmar",
    response_model=InformeFirmadoResponse,
    summary="Firmar y cerrar informe de Ginecología y Obstetricia",
)
async def firmar_informe_ginecologia(
    id_consulta: uuid.UUID,
    datos: FirmarInformeRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    usuario=Depends(require_roles(*ROLES_GINECO)),
):
    """
    Firma digitalmente el informe final de una consulta de Ginecología y Obstetricia.
    **Esta acción es IRREVERSIBLE.**

    Una vez firmado:
    - El informe queda almacenado de forma permanente.
    - La consulta ya no puede ser modificada.
    - El AuditLog registra quién firmó y cuándo.

    - Requiere: MEDICO_GINECO_OBSTETRICIA o ARQUITECTO_SISTEMA.
    """
    result = await db.execute(
        select(Consulta).where(
            Consulta.id == id_consulta,
            Consulta.especialidad == "Ginecología y Obstetricia",
            Consulta.activa == True,
        )
    )
    consulta = result.scalar_one_or_none()
    if not consulta:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Consulta de Ginecología y Obstetricia {id_consulta} no encontrada.",
        )

    if consulta.informe_firmado:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="El informe ya fue firmado previamente. No se puede firmar dos veces.",
        )

    # Advertencia clínica: verificar consentimiento si hay procedimiento quirúrgico planeado
    result_det = await db.execute(
        select(ConsultaGinecologiaObstetricia).where(
            ConsultaGinecologiaObstetricia.id_consulta == id_consulta
        )
    )
    detalle = result_det.scalar_one_or_none()
    if detalle and detalle.preferencia_abordaje_quirurgico and not detalle.hl7_fhir_compatible:
        logger.warning(
            f"[GINECOLOGÍA] Firmando informe {id_consulta} con procedimiento quirúrgico "
            f"planeado ({detalle.preferencia_abordaje_quirurgico}) — verificar consentimiento informado."
        )

    # Firmar el informe
    ahora = datetime.now(timezone.utc)
    consulta.informe_generado = datos.informe_final
    consulta.informe_firmado = True

    await registrar_evento(
        db=db,
        accion=AccionAudit.CONSULTA_FIRMADA,
        recurso="ginecologia_obstetricia",
        usuario=usuario,
        id_recurso=str(id_consulta),
        request=request,
        metadatos={
            "firmado_en": ahora.isoformat(),
            "longitud_informe": len(datos.informe_final),
        },
    )

    await db.commit()

    logger.info(
        f"[GINECOLOGÍA] Informe {id_consulta} firmado por {usuario.correo} "
        f"el {ahora.isoformat()}"
    )

    return InformeFirmadoResponse(
        id_consulta=id_consulta,
        informe_firmado=True,
        firmado_por=usuario.nombre_completo,
        firmado_en=ahora,
        mensaje=(
            f"Informe de Ginecología y Obstetricia firmado correctamente. "
            f"Consulta cerrada el {ahora.strftime('%d/%m/%Y %H:%M')} UTC."
        ),
    )


# ─────────────────────────────────────────────────────────────
# GET /consultas/ginecologia/paciente/{id_paciente}
# ─────────────────────────────────────────────────────────────
@router.get(
    "/paciente/{id_paciente}",
    response_model=list[ConsultaGinecologiaResponse],
    summary="Listar todas las consultas de Ginecología y Obstetricia de un paciente",
)
async def listar_consultas_ginecologia_paciente(
    id_paciente: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    usuario=Depends(get_current_user),
):
    """
    Retorna el historial completo de consultas de Ginecología y Obstetricia de un paciente,
    ordenadas de más reciente a más antigua.

    - Requiere: cualquier usuario autenticado.
    """
    # Verificar que el paciente existe
    result_pac = await db.execute(
        select(Paciente).where(Paciente.id == id_paciente)
    )
    if not result_pac.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Paciente {id_paciente} no encontrado.",
        )

    # Obtener consultas + detalles
    result = await db.execute(
        select(Consulta, ConsultaGinecologiaObstetricia)
        .join(
            ConsultaGinecologiaObstetricia,
            ConsultaGinecologiaObstetricia.id_consulta == Consulta.id,
        )
        .where(
            Consulta.id_paciente == id_paciente,
            Consulta.especialidad == "Ginecología y Obstetricia",
            Consulta.activa == True,
        )
        .order_by(Consulta.fecha_consulta.desc())
    )
    filas = result.all()

    return [_build_ginecologia_response(c, d) for c, d in filas]
