# ═══════════════════════════════════════════════════════════
# app/routers/consultas_mastologia.py — Router de Mastología
# HCE-MedPro v2.0
#
# Ley del Expediente Único (3 capas):
#   POST /   → crea Consulta base + ConsultaMastologia (atómico)
#   GET  /{id} → retorna JOIN de ambas capas
#   PUT  /{id} → actualiza datos de especialización
#   POST /{id}/firmar → firma irreversible del informe
#
# Seguridad:
#   - JWT obligatorio en todos los endpoints
#   - Solo MEDICO_MASTOLOGIA y ARQUITECTO_SISTEMA modifican
#   - Auditoría médica de toda acción
# ═══════════════════════════════════════════════════════════
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime, timezone
import uuid
import logging

from app.database import get_db
from app.models.models import Consulta, ConsultaMastologia, Paciente
from app.schemas.consulta import (
    ConsultaMastologiaCreate,
    ConsultaMastologiaUpdate,
    ConsultaMastologiaResponse,
    FirmarInformeRequest,
    InformeFirmadoResponse,
)
from app.services.audit_service import registrar_evento
from app.models.audit_log import AccionAudit
from app.utils.security import get_current_user, require_roles

router = APIRouter(prefix="/consultas/mastologia", tags=["Mastología"])
logger = logging.getLogger(__name__)

# Roles autorizados para crear y modificar consultas de Mastología
ROLES_MASTOLOGIA = ("MEDICO_MASTOLOGIA", "ARQUITECTO_SISTEMA")


# ─────────────────────────────────────────────────────────────
# Función auxiliar: construir la respuesta unificada (JOIN 3 capas)
# ─────────────────────────────────────────────────────────────
def _build_mastologia_response(
    consulta: Consulta,
    detalle: ConsultaMastologia,
) -> ConsultaMastologiaResponse:
    """
    Une los datos de la capa base (Consulta) con la capa de especialización
    (ConsultaMastologia) para construir la respuesta JSON unificada.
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
        "id_detalle_mastologia": detalle.id,
        "menarquia": detalle.menarquia,
        "gesta": detalle.gesta,
        "para": detalle.para,
        "abortos": detalle.abortos,
        "cesareas": detalle.cesareas,
        "menopausia": detalle.menopausia,
        "edad_menopausia": detalle.edad_menopausia,
        "lactancia": detalle.lactancia,
        "meses_lactancia": detalle.meses_lactancia,
        "uso_anticonceptivos": detalle.uso_anticonceptivos,
        "tipo_anticonceptivo": detalle.tipo_anticonceptivo,
        "terapia_hormonal": detalle.terapia_hormonal,
        "cancer_mama_familiar": detalle.cancer_mama_familiar,
        "parentesco_edad_cancer_mama": detalle.parentesco_edad_cancer_mama,
        "cancer_ovario_pancreas_prostata_familiar": detalle.cancer_ovario_pancreas_prostata_familiar,
        "enfermedad_actual": detalle.enfermedad_actual,
        "mastograma_data": detalle.mastograma_data,
        "eco_mamario": detalle.eco_mamario,
        "mamografia": detalle.mamografia,
        "birads_derecha": detalle.birads_derecha,
        "birads_izquierda": detalle.birads_izquierda,
        "justificacion_birads": detalle.justificacion_birads,
        "nota_adicional_birads": detalle.nota_adicional_birads,
        "tnm_t": detalle.tnm_t,
        "tnm_n": detalle.tnm_n,
        "tnm_m": detalle.tnm_m,
        "estadio_clinico": detalle.estadio_clinico,
        "inmunohistoquimica": detalle.inmunohistoquimica,
        "plan_manejo": detalle.plan_manejo,
        "proxima_cita_dias": detalle.proxima_cita_dias,
        "medicamentos": detalle.medicamentos,
        "estudios_solicitados": detalle.estudios_solicitados,
    }
    return ConsultaMastologiaResponse(**data)


# ─────────────────────────────────────────────────────────────
# POST /consultas/mastologia/
# ─────────────────────────────────────────────────────────────
@router.post(
    "/",
    response_model=ConsultaMastologiaResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Crear nueva consulta de Mastología",
)
async def crear_consulta_mastologia(
    datos: ConsultaMastologiaCreate,
    request: Request,
    db: AsyncSession = Depends(get_db),
    usuario=Depends(require_roles(*ROLES_MASTOLOGIA)),
):
    """
    Crea una consulta de Mastología siguiendo la Ley del Expediente Único.

    **Flujo atómico (transacción única):**
    1. Verifica que el paciente existe y está activo.
    2. Crea el registro en la tabla `consultas` (Capa 2).
    3. Crea el registro en `consultas_mastologia` (Capa 3).
    4. Registra el evento en el AuditLog médico.

    - Requiere: MEDICO_MASTOLOGIA o ARQUITECTO_SISTEMA.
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
        especialidad="Mastología",
        tipo_consulta=datos.tipo_consulta,
        motivo_consulta=datos.motivo_consulta,
        informe_firmado=False,
        activa=True,
    )
    db.add(consulta_base)
    await db.flush()  # Obtener ID antes del commit (requerimiento del MASTER_PROMPT)

    # 3. Crear detalle de Mastología (Capa 3)
    detalle = ConsultaMastologia(
        id_consulta=consulta_base.id,
        menarquia=datos.menarquia,
        gesta=datos.gesta,
        para=datos.para,
        abortos=datos.abortos,
        cesareas=datos.cesareas,
        menopausia=datos.menopausia,
        edad_menopausia=datos.edad_menopausia,
        lactancia=datos.lactancia,
        meses_lactancia=datos.meses_lactancia,
        uso_anticonceptivos=datos.uso_anticonceptivos,
        tipo_anticonceptivo=datos.tipo_anticonceptivo,
        terapia_hormonal=datos.terapia_hormonal,
        cancer_mama_familiar=datos.cancer_mama_familiar,
        parentesco_edad_cancer_mama=datos.parentesco_edad_cancer_mama,
        cancer_ovario_pancreas_prostata_familiar=datos.cancer_ovario_pancreas_prostata_familiar,
        enfermedad_actual=datos.enfermedad_actual,
        mastograma_data=datos.mastograma_data,
        eco_mamario=datos.eco_mamario,
        mamografia=datos.mamografia,
        birads_derecha=datos.birads_derecha,
        birads_izquierda=datos.birads_izquierda,
        justificacion_birads=datos.justificacion_birads,
        nota_adicional_birads=datos.nota_adicional_birads,
        tnm_t=datos.tnm_t,
        tnm_n=datos.tnm_n,
        tnm_m=datos.tnm_m,
        estadio_clinico=datos.estadio_clinico,
        inmunohistoquimica=datos.inmunohistoquimica,
        plan_manejo=datos.plan_manejo,
        proxima_cita_dias=datos.proxima_cita_dias,
        medicamentos=[m.model_dump() for m in datos.medicamentos] if datos.medicamentos else None,
        estudios_solicitados=[e.model_dump() for e in datos.estudios_solicitados] if datos.estudios_solicitados else None,
    )
    db.add(detalle)

    # 4. AuditLog médico obligatorio
    await registrar_evento(
        db=db,
        accion=AccionAudit.CONSULTA_CREADA,
        recurso="mastologia",
        usuario=usuario,
        id_recurso=str(consulta_base.id),
        request=request,
        metadatos={
            "id_paciente": str(datos.id_paciente),
            "tipo_consulta": datos.tipo_consulta,
            "birads_d": datos.birads_derecha,
            "birads_i": datos.birads_izquierda,
            "tnm": f"{datos.tnm_t or '-'}/{datos.tnm_n or '-'}/{datos.tnm_m or '-'}",
        },
    )

    await db.commit()
    await db.refresh(consulta_base)
    await db.refresh(detalle)

    logger.info(
        f"[MASTOLOGÍA] Consulta {consulta_base.id} creada para paciente "
        f"{paciente.nombre_completo} por {usuario.correo}"
    )

    return _build_mastologia_response(consulta_base, detalle)


# ─────────────────────────────────────────────────────────────
# GET /consultas/mastologia/{id_consulta}
# ─────────────────────────────────────────────────────────────
@router.get(
    "/{id_consulta}",
    response_model=ConsultaMastologiaResponse,
    summary="Obtener consulta de Mastología por ID",
)
async def obtener_consulta_mastologia(
    id_consulta: uuid.UUID,
    request: Request,
    db: AsyncSession = Depends(get_db),
    usuario=Depends(get_current_user),
):
    """
    Retorna la consulta de Mastología completa (JOIN de 3 capas).

    **Respuesta unificada:** Capa base (Consulta) + Capa especialización (Mastología).

    - Requiere: cualquier usuario autenticado.
    """
    # Obtener consulta base
    result = await db.execute(
        select(Consulta).where(
            Consulta.id == id_consulta,
            Consulta.especialidad == "Mastología",
            Consulta.activa == True,
        )
    )
    consulta = result.scalar_one_or_none()
    if not consulta:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Consulta de Mastología con ID {id_consulta} no encontrada.",
        )

    # Obtener detalle de Mastología
    result_det = await db.execute(
        select(ConsultaMastologia).where(
            ConsultaMastologia.id_consulta == id_consulta
        )
    )
    detalle = result_det.scalar_one_or_none()
    if not detalle:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="La consulta existe pero no tiene datos de Mastología asociados.",
        )

    await registrar_evento(
        db=db,
        accion=AccionAudit.PACIENTE_CONSULTADO,
        recurso="mastologia",
        usuario=usuario,
        id_recurso=str(id_consulta),
        request=request,
    )
    await db.commit()

    return _build_mastologia_response(consulta, detalle)


# ─────────────────────────────────────────────────────────────
# PUT /consultas/mastologia/{id_consulta}
# ─────────────────────────────────────────────────────────────
@router.put(
    "/{id_consulta}",
    response_model=ConsultaMastologiaResponse,
    summary="Actualizar consulta de Mastología",
)
async def actualizar_consulta_mastologia(
    id_consulta: uuid.UUID,
    datos: ConsultaMastologiaUpdate,
    request: Request,
    db: AsyncSession = Depends(get_db),
    usuario=Depends(require_roles(*ROLES_MASTOLOGIA)),
):
    """
    Actualiza los datos de una consulta de Mastología existente.
    Solo actualiza los campos enviados (PATCH semántico).

    **Restricción:** No se puede actualizar una consulta con informe firmado.

    - Requiere: MEDICO_MASTOLOGIA o ARQUITECTO_SISTEMA.
    """
    # Obtener consulta base
    result = await db.execute(
        select(Consulta).where(
            Consulta.id == id_consulta,
            Consulta.especialidad == "Mastología",
        )
    )
    consulta = result.scalar_one_or_none()
    if not consulta:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Consulta de Mastología {id_consulta} no encontrada.",
        )

    # Bloquear edición si el informe ya fue firmado
    if consulta.informe_firmado:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Esta consulta ya tiene un informe firmado. "
                   "No se puede modificar una vez firmada.",
        )

    # Obtener detalle de Mastología
    result_det = await db.execute(
        select(ConsultaMastologia).where(
            ConsultaMastologia.id_consulta == id_consulta
        )
    )
    detalle = result_det.scalar_one_or_none()
    if not detalle:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No se encontraron datos de Mastología para esta consulta.",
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
        recurso="mastologia",
        usuario=usuario,
        id_recurso=str(id_consulta),
        request=request,
        metadatos={"campos_actualizados": list(campos_detalle.keys())},
    )

    await db.commit()
    await db.refresh(consulta)
    await db.refresh(detalle)

    return _build_mastologia_response(consulta, detalle)


# ─────────────────────────────────────────────────────────────
# POST /consultas/mastologia/{id_consulta}/reabrir
# ─────────────────────────────────────────────────────────────
@router.post(
    "/{id_consulta}/reabrir",
    response_model=ConsultaMastologiaResponse,
    summary="Reabrir consulta de Mastología (volver a estado borrador/editable)",
)
async def reabrir_consulta_mastologia(
    id_consulta: uuid.UUID,
    request: Request,
    db: AsyncSession = Depends(get_db),
    usuario=Depends(require_roles(*ROLES_MASTOLOGIA)),
):
    """
    Permite reabrir una consulta previamente firmada para corregir o agregar
    información médica complementaria.
    """
    result = await db.execute(
        select(Consulta).where(
            Consulta.id == id_consulta,
            Consulta.especialidad == "Mastología",
            Consulta.activa == True,
        )
    )
    consulta = result.scalar_one_or_none()
    if not consulta:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Consulta de Mastología {id_consulta} no encontrada.",
        )

    result_det = await db.execute(
        select(ConsultaMastologia).where(
            ConsultaMastologia.id_consulta == id_consulta
        )
    )
    detalle = result_det.scalar_one_or_none()
    if not detalle:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No se encontraron datos de Mastología para esta consulta.",
        )

    consulta.informe_firmado = False
    await registrar_evento(
        db=db,
        accion=AccionAudit.CONSULTA_ACTUALIZADA,
        recurso="mastologia",
        usuario=usuario,
        id_recurso=str(id_consulta),
        request=request,
        metadatos={"accion": "reabrir_consulta"},
    )
    await db.commit()
    await db.refresh(consulta)
    await db.refresh(detalle)

    logger.info(f"[MASTOLOGÍA] Consulta {id_consulta} reabierta por {usuario.correo}")
    return _build_mastologia_response(consulta, detalle)


# ─────────────────────────────────────────────────────────────
# POST /consultas/mastologia/{id_consulta}/firmar
# ─────────────────────────────────────────────────────────────
@router.post(
    "/{id_consulta}/firmar",
    response_model=InformeFirmadoResponse,
    summary="Firmar y cerrar informe de Mastología",
)
async def firmar_informe_mastologia(
    id_consulta: uuid.UUID,
    datos: FirmarInformeRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    usuario=Depends(require_roles(*ROLES_MASTOLOGIA)),
):
    """
    Firma digitalmente el informe final de una consulta de Mastología.
    **Esta acción es IRREVERSIBLE.**

    Una vez firmado:
    - El informe queda almacenado de forma permanente.
    - La consulta ya no puede ser modificada.
    - El AuditLog registra quién firmó y cuándo.

    - Requiere: MEDICO_MASTOLOGIA o ARQUITECTO_SISTEMA.
    """
    result = await db.execute(
        select(Consulta).where(
            Consulta.id == id_consulta,
            Consulta.especialidad == "Mastología",
            Consulta.activa == True,
        )
    )
    consulta = result.scalar_one_or_none()
    if not consulta:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Consulta de Mastología {id_consulta} no encontrada.",
        )

    if consulta.informe_firmado:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="El informe ya fue firmado previamente. No se puede firmar dos veces.",
        )

    # Firmar el informe
    ahora = datetime.now(timezone.utc)
    consulta.informe_generado = datos.informe_final
    consulta.informe_firmado = True

    await registrar_evento(
        db=db,
        accion=AccionAudit.CONSULTA_FIRMADA,
        recurso="mastologia",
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
        f"[MASTOLOGÍA] Informe {id_consulta} firmado por {usuario.correo} "
        f"el {ahora.isoformat()}"
    )

    return InformeFirmadoResponse(
        id_consulta=id_consulta,
        informe_firmado=True,
        firmado_por=usuario.nombre_completo,
        firmado_en=ahora,
        mensaje=(
            f"Informe de Mastología firmado correctamente. "
            f"Consulta cerrada el {ahora.strftime('%d/%m/%Y %H:%M')} UTC."
        ),
    )


# ─────────────────────────────────────────────────────────────
# GET /consultas/mastologia/paciente/{id_paciente}
# ─────────────────────────────────────────────────────────────
@router.get(
    "/paciente/{id_paciente}",
    response_model=list[ConsultaMastologiaResponse],
    summary="Listar todas las consultas de Mastología de un paciente",
)
async def listar_consultas_paciente(
    id_paciente: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    usuario=Depends(get_current_user),
):
    """
    Retorna el historial completo de consultas de Mastología de un paciente,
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
        select(Consulta, ConsultaMastologia)
        .join(ConsultaMastologia, ConsultaMastologia.id_consulta == Consulta.id)
        .where(
            Consulta.id_paciente == id_paciente,
            Consulta.especialidad == "Mastología",
            Consulta.activa == True,
        )
        .order_by(Consulta.fecha_consulta.desc())
    )
    filas = result.all()

    return [_build_mastologia_response(c, d) for c, d in filas]
