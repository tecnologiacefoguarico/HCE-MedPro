# ═══════════════════════════════════════════════════════════
# app/routers/consultas_cirugia.py — Router de Cirugía General
# HCE-MedPro v2.0
#
# Ley del Expediente Único (3 capas):
#   POST /   → crea Consulta base + ConsultaCirugiaGeneral (atómico)
#   GET  /{id} → retorna JOIN de ambas capas
#   PUT  /{id} → actualiza datos de especialización
#   POST /{id}/firmar → firma irreversible del informe operatorio
#
# Escalas clínicas integradas: ASA (I-VI), Charlson multicomorbilidad
# Seguridad: JWT + RBAC + AuditLog en toda acción
# ═══════════════════════════════════════════════════════════
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime, timezone
import uuid
import logging

from app.database import get_db
from app.models.models import Consulta, ConsultaCirugiaGeneral, Paciente
from app.schemas.consulta import (
    ConsultaCirugiaCreate,
    ConsultaCirugiaUpdate,
    ConsultaCirugiaResponse,
    FirmarInformeRequest,
    InformeFirmadoResponse,
)
from app.services.audit_service import registrar_evento
from app.models.audit_log import AccionAudit
from app.utils.security import get_current_user, require_roles

router = APIRouter(prefix="/consultas/cirugia", tags=["Cirugía General"])
logger = logging.getLogger(__name__)

# Roles autorizados para crear y modificar consultas de Cirugía General
ROLES_CIRUGIA = ("MEDICO_CIRUGIA", "ARQUITECTO_SISTEMA")


# ─────────────────────────────────────────────────────────────
# Función auxiliar: construir respuesta unificada (JOIN 3 capas)
# ─────────────────────────────────────────────────────────────
def _build_cirugia_response(
    consulta: Consulta,
    detalle: ConsultaCirugiaGeneral,
) -> ConsultaCirugiaResponse:
    """
    Une los datos de la capa base (Consulta) con la capa de especialización
    (ConsultaCirugiaGeneral) para construir la respuesta JSON unificada.
    Calcula el IMC en tiempo real si hay peso y talla.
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
        "id_detalle_cirugia": detalle.id,
        "enfermedad_actual": detalle.enfermedad_actual,
        "antecedentes": detalle.antecedentes,
        "presion_arterial": detalle.presion_arterial,
        "frecuencia_cardiaca": detalle.frecuencia_cardiaca,
        "frecuencia_respiratoria": detalle.frecuencia_respiratoria,
        "temperatura": detalle.temperatura,
        "saturacion_o2": detalle.saturacion_o2,
        "peso_kg": detalle.peso_kg,
        "talla_cm": detalle.talla_cm,
        # IMC calculado dinámicamente (no almacenado — propiedad del ORM)
        "imc": detalle.imc,
        "asa": detalle.asa,
        "justificacion_asa": detalle.justificacion_asa,
        "charlson_score": detalle.charlson_score,
        "charlson_comorbilidades": detalle.charlson_comorbilidades,
        "charlson_mortalidad_10a": detalle.charlson_mortalidad_10a,
        "examen_abdominal": detalle.examen_abdominal,
        "estudios_complementarios": detalle.estudios_complementarios,
        "procedimiento_planeado": detalle.procedimiento_planeado,
        "consentimiento_firmado": detalle.consentimiento_firmado,
        "tecnica_anestesia": detalle.tecnica_anestesia,
        "tiempo_quirurgico_min": detalle.tiempo_quirurgico_min,
        "diagnosticos": detalle.diagnosticos,
        "plan_manejo": detalle.plan_manejo,
        "medicamentos": detalle.medicamentos,
        "proxima_cita_dias": detalle.proxima_cita_dias,
        "informacion_adicional": detalle.informacion_adicional,
    }
    return ConsultaCirugiaResponse(**data)


# ─────────────────────────────────────────────────────────────
# POST /consultas/cirugia/
# ─────────────────────────────────────────────────────────────
@router.post(
    "/",
    response_model=ConsultaCirugiaResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Crear nueva consulta de Cirugía General",
)
async def crear_consulta_cirugia(
    datos: ConsultaCirugiaCreate,
    request: Request,
    db: AsyncSession = Depends(get_db),
    usuario=Depends(require_roles(*ROLES_CIRUGIA)),
):
    """
    Crea una consulta de Cirugía General siguiendo la Ley del Expediente Único.

    **Flujo atómico (transacción única):**
    1. Verifica que el paciente existe y está activo.
    2. Crea el registro en la tabla `consultas` (Capa 2).
    3. Crea el registro en `consultas_cirugia_general` (Capa 3).
    4. Registra el evento en el AuditLog médico.

    **Escalas clínicas registradas:**
    - ASA (I-VI): Riesgo anestésico preoperatorio.
    - Signos vitales + IMC (calculado dinámicamente).

    - Requiere: MEDICO_CIRUGIA o ARQUITECTO_SISTEMA.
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
        especialidad="Cirugía General",
        tipo_consulta=datos.tipo_consulta,
        motivo_consulta=datos.motivo_consulta,
        informe_firmado=False,
        activa=True,
    )
    db.add(consulta_base)
    await db.flush()  # Obtener ID para la FK (requerimiento MASTER_PROMPT)

    # 3. Crear detalle de Cirugía General (Capa 3)
    detalle = ConsultaCirugiaGeneral(
        id_consulta=consulta_base.id,
        enfermedad_actual=datos.enfermedad_actual,
        antecedentes=datos.antecedentes,
        presion_arterial=datos.presion_arterial,
        frecuencia_cardiaca=datos.frecuencia_cardiaca,
        frecuencia_respiratoria=datos.frecuencia_respiratoria,
        temperatura=datos.temperatura,
        saturacion_o2=datos.saturacion_o2,
        peso_kg=datos.peso_kg,
        talla_cm=datos.talla_cm,
        asa=datos.asa,
        justificacion_asa=datos.justificacion_asa,
        charlson_score=datos.charlson_score,
        charlson_comorbilidades=datos.charlson_comorbilidades,
        charlson_mortalidad_10a=datos.charlson_mortalidad_10a,
        examen_abdominal=datos.examen_abdominal,
        estudios_complementarios=datos.estudios_complementarios,
        procedimiento_planeado=datos.procedimiento_planeado,
        consentimiento_firmado=datos.consentimiento_firmado,
        tecnica_anestesia=datos.tecnica_anestesia,
        tiempo_quirurgico_min=datos.tiempo_quirurgico_min,
        diagnosticos=[d.model_dump() for d in datos.diagnosticos] if datos.diagnosticos else None,
        plan_manejo=datos.plan_manejo,
        medicamentos=[m.model_dump() for m in datos.medicamentos] if datos.medicamentos else None,
        proxima_cita_dias=datos.proxima_cita_dias,
        informacion_adicional=datos.informacion_adicional,
    )
    db.add(detalle)

    # 4. AuditLog médico obligatorio
    await registrar_evento(
        db=db,
        accion=AccionAudit.CONSULTA_CREADA,
        recurso="cirugia_general",
        usuario=usuario,
        id_recurso=str(consulta_base.id),
        request=request,
        metadatos={
            "id_paciente": str(datos.id_paciente),
            "tipo_consulta": datos.tipo_consulta,
            "asa": datos.asa,
            "charlson_score": datos.charlson_score,
            "procedimiento": datos.procedimiento_planeado,
        },
    )

    await db.commit()
    await db.refresh(consulta_base)
    await db.refresh(detalle)

    logger.info(
        f"[CIRUGÍA] Consulta {consulta_base.id} creada para paciente "
        f"{paciente.nombre_completo} | ASA: {datos.asa} | Charlson: {datos.charlson_score} "
        f"por {usuario.correo}"
    )

    return _build_cirugia_response(consulta_base, detalle)


# ─────────────────────────────────────────────────────────────
# GET /consultas/cirugia/{id_consulta}
# ─────────────────────────────────────────────────────────────
@router.get(
    "/{id_consulta}",
    response_model=ConsultaCirugiaResponse,
    summary="Obtener consulta de Cirugía General por ID",
)
async def obtener_consulta_cirugia(
    id_consulta: uuid.UUID,
    request: Request,
    db: AsyncSession = Depends(get_db),
    usuario=Depends(get_current_user),
):
    """
    Retorna la consulta de Cirugía General completa (JOIN de 3 capas).

    **Respuesta unificada:** Capa base + Capa especialización.
    El IMC se calcula dinámicamente si hay peso y talla.

    - Requiere: cualquier usuario autenticado.
    """
    result = await db.execute(
        select(Consulta).where(
            Consulta.id == id_consulta,
            Consulta.especialidad == "Cirugía General",
            Consulta.activa == True,
        )
    )
    consulta = result.scalar_one_or_none()
    if not consulta:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Consulta de Cirugía General con ID {id_consulta} no encontrada.",
        )

    result_det = await db.execute(
        select(ConsultaCirugiaGeneral).where(
            ConsultaCirugiaGeneral.id_consulta == id_consulta
        )
    )
    detalle = result_det.scalar_one_or_none()
    if not detalle:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="La consulta existe pero no tiene datos de Cirugía General asociados.",
        )

    await registrar_evento(
        db=db,
        accion=AccionAudit.PACIENTE_CONSULTADO,
        recurso="cirugia_general",
        usuario=usuario,
        id_recurso=str(id_consulta),
        request=request,
    )
    await db.commit()

    return _build_cirugia_response(consulta, detalle)


# ─────────────────────────────────────────────────────────────
# PUT /consultas/cirugia/{id_consulta}
# ─────────────────────────────────────────────────────────────
@router.put(
    "/{id_consulta}",
    response_model=ConsultaCirugiaResponse,
    summary="Actualizar consulta de Cirugía General",
)
async def actualizar_consulta_cirugia(
    id_consulta: uuid.UUID,
    datos: ConsultaCirugiaUpdate,
    request: Request,
    db: AsyncSession = Depends(get_db),
    usuario=Depends(require_roles(*ROLES_CIRUGIA)),
):
    """
    Actualiza los datos de una consulta de Cirugía General existente.
    Solo actualiza los campos enviados (PATCH semántico).

    **Restricción:** No se puede actualizar una consulta con informe firmado.

    - Requiere: MEDICO_CIRUGIA o ARQUITECTO_SISTEMA.
    """
    result = await db.execute(
        select(Consulta).where(
            Consulta.id == id_consulta,
            Consulta.especialidad == "Cirugía General",
        )
    )
    consulta = result.scalar_one_or_none()
    if not consulta:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Consulta de Cirugía General {id_consulta} no encontrada.",
        )

    if consulta.informe_firmado:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Esta consulta ya tiene un informe operatorio firmado. "
                   "No se puede modificar.",
        )

    result_det = await db.execute(
        select(ConsultaCirugiaGeneral).where(
            ConsultaCirugiaGeneral.id_consulta == id_consulta
        )
    )
    detalle = result_det.scalar_one_or_none()
    if not detalle:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No se encontraron datos de Cirugía General para esta consulta.",
        )

    # Actualizar capa base
    campos_base = {"motivo_consulta", "tipo_consulta"}
    for campo in campos_base:
        valor = getattr(datos, campo, None)
        if valor is not None:
            setattr(consulta, campo, valor)

    # Actualizar capa especialización
    campos_detalle = datos.model_dump(exclude_none=True, exclude=campos_base)
    for campo, valor in campos_detalle.items():
        if campo == "diagnosticos" and valor:
            valor = [v.model_dump() if hasattr(v, "model_dump") else v for v in valor]
        if campo == "medicamentos" and valor:
            valor = [v.model_dump() if hasattr(v, "model_dump") else v for v in valor]
        setattr(detalle, campo, valor)

    await registrar_evento(
        db=db,
        accion=AccionAudit.CONSULTA_ACTUALIZADA,
        recurso="cirugia_general",
        usuario=usuario,
        id_recurso=str(id_consulta),
        request=request,
        metadatos={"campos_actualizados": list(campos_detalle.keys())},
    )

    await db.commit()
    await db.refresh(consulta)
    await db.refresh(detalle)

    return _build_cirugia_response(consulta, detalle)


# ─────────────────────────────────────────────────────────────
# POST /consultas/cirugia/{id_consulta}/firmar
# ─────────────────────────────────────────────────────────────
@router.post(
    "/{id_consulta}/firmar",
    response_model=InformeFirmadoResponse,
    summary="Firmar y cerrar informe operatorio de Cirugía General",
)
async def firmar_informe_cirugia(
    id_consulta: uuid.UUID,
    datos: FirmarInformeRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    usuario=Depends(require_roles(*ROLES_CIRUGIA)),
):
    """
    Firma digitalmente el informe operatorio de una consulta de Cirugía General.
    **Esta acción es IRREVERSIBLE.**

    Requisito clínico: Se recomienda verificar que el consentimiento informado
    esté registrado antes de firmar un informe preoperatorio.

    - Requiere: MEDICO_CIRUGIA o ARQUITECTO_SISTEMA.
    """
    result = await db.execute(
        select(Consulta).where(
            Consulta.id == id_consulta,
            Consulta.especialidad == "Cirugía General",
            Consulta.activa == True,
        )
    )
    consulta = result.scalar_one_or_none()
    if not consulta:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Consulta de Cirugía General {id_consulta} no encontrada.",
        )

    if consulta.informe_firmado:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="El informe operatorio ya fue firmado previamente.",
        )

    # Advertencia clínica: verificar consentimiento si es preoperatorio
    if consulta.tipo_consulta == "Preoperatorio":
        result_det = await db.execute(
            select(ConsultaCirugiaGeneral).where(
                ConsultaCirugiaGeneral.id_consulta == id_consulta
            )
        )
        detalle = result_det.scalar_one_or_none()
        if detalle and not detalle.consentimiento_firmado:
            logger.warning(
                f"[CIRUGÍA] Firmando informe preoperatorio {id_consulta} "
                f"sin consentimiento registrado."
            )

    ahora = datetime.now(timezone.utc)
    consulta.informe_generado = datos.informe_final
    consulta.informe_firmado = True

    await registrar_evento(
        db=db,
        accion=AccionAudit.CONSULTA_FIRMADA,
        recurso="cirugia_general",
        usuario=usuario,
        id_recurso=str(id_consulta),
        request=request,
        metadatos={
            "firmado_en": ahora.isoformat(),
            "tipo_consulta": consulta.tipo_consulta,
            "longitud_informe": len(datos.informe_final),
        },
    )

    await db.commit()

    logger.info(
        f"[CIRUGÍA] Informe operatorio {id_consulta} firmado por {usuario.correo} "
        f"el {ahora.isoformat()}"
    )

    return InformeFirmadoResponse(
        id_consulta=id_consulta,
        informe_firmado=True,
        firmado_por=usuario.nombre_completo,
        firmado_en=ahora,
        mensaje=(
            f"Informe operatorio de Cirugía General firmado correctamente. "
            f"Consulta cerrada el {ahora.strftime('%d/%m/%Y %H:%M')} UTC."
        ),
    )


# ─────────────────────────────────────────────────────────────
# GET /consultas/cirugia/paciente/{id_paciente}
# ─────────────────────────────────────────────────────────────
@router.get(
    "/paciente/{id_paciente}",
    response_model=list[ConsultaCirugiaResponse],
    summary="Listar todas las consultas de Cirugía General de un paciente",
)
async def listar_consultas_cirugia_paciente(
    id_paciente: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    usuario=Depends(get_current_user),
):
    """
    Retorna el historial completo de consultas de Cirugía General de un paciente,
    ordenadas de más reciente a más antigua.

    - Requiere: cualquier usuario autenticado.
    """
    result_pac = await db.execute(
        select(Paciente).where(Paciente.id == id_paciente)
    )
    if not result_pac.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Paciente {id_paciente} no encontrado.",
        )

    result = await db.execute(
        select(Consulta, ConsultaCirugiaGeneral)
        .join(
            ConsultaCirugiaGeneral,
            ConsultaCirugiaGeneral.id_consulta == Consulta.id,
        )
        .where(
            Consulta.id_paciente == id_paciente,
            Consulta.especialidad == "Cirugía General",
            Consulta.activa == True,
        )
        .order_by(Consulta.fecha_consulta.desc())
    )
    filas = result.all()

    return [_build_cirugia_response(c, d) for c, d in filas]
