# ═══════════════════════════════════════════════════════════
# app/routers/pacientes.py — CRUD Pacientes + Búsqueda
# ═══════════════════════════════════════════════════════════
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_, and_, text
from typing import Optional
import uuid
import re
import unicodedata
import logging

from app.database import get_db
from app.models.models import Paciente
from app.schemas.paciente import (
    PacienteCreate, PacienteUpdate, PacienteResponse, PacienteListResponse
)
from app.utils.security import get_current_user, require_roles

router = APIRouter(prefix="/pacientes", tags=["Pacientes"])
logger = logging.getLogger(__name__)


def _normalizar_texto(texto: str) -> str:
    """Elimina acentos y pasa a minúsculas para comparaciones insensibles a tildes."""
    return "".join(
        c for c in unicodedata.normalize("NFD", texto)
        if unicodedata.category(c) != "Mn"
    ).lower()


@router.post(
    "/",
    response_model=PacienteResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar nuevo paciente",
)
async def crear_paciente(
    datos: PacienteCreate,
    db: AsyncSession = Depends(get_db),
    usuario=Depends(require_roles("ARQUITECTO_SISTEMA", "MEDICO_MASTOLOGIA", "MEDICO_CIRUGIA", "MEDICO_GINECO_OBSTETRICIA")),
):
    """
    Crea un nuevo expediente de paciente.
    
    - Verifica unicidad de cédula automáticamente (insensible a puntos/guiones)
    - Genera número de expediente secuencial: EXP-YYYY-NNNN
    - Calcula la edad a partir de la fecha de nacimiento
    """
    logger.info(f"Creando paciente con datos: {datos.model_dump(exclude_unset=True)}")

    # Verificar unicidad de cédula (normalizando puntos y guiones)
    cedula_limpia = re.sub(r"\D", "", datos.cedula_identidad)
    condiciones_cedula = [Paciente.cedula_identidad == datos.cedula_identidad]
    if cedula_limpia:
        condiciones_cedula.append(
            func.replace(func.replace(Paciente.cedula_identidad, ".", ""), "-", "") == cedula_limpia
        )

    existing = await db.execute(
        select(Paciente).where(or_(*condiciones_cedula))
    )
    paciente_existente = existing.scalar_one_or_none()
    if paciente_existente:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "mensaje": f"Ya existe un paciente registrado con la cédula {datos.cedula_identidad}.",
                "id_paciente": str(paciente_existente.id),
                "nro_expediente": paciente_existente.nro_expediente,
                "nombre_completo": f"{paciente_existente.nombres} {paciente_existente.apellidos}",
                "cedula_identidad": paciente_existente.cedula_identidad,
            }
        )

    # Generar número de expediente
    nro = await _generar_nro_expediente(db)

    paciente = Paciente(**datos.model_dump(), nro_expediente=nro)
    db.add(paciente)
    await db.flush()

    logger.info(f"Paciente creado: {paciente.nro_expediente} por usuario {usuario.id}")
    return paciente


@router.get(
    "/",
    response_model=PacienteListResponse,
    summary="Listar pacientes",
)
async def listar_pacientes(
    busqueda: Optional[str] = Query(None, description="Buscar por nombre, apellido, cédula o expediente"),
    q: Optional[str] = Query(None, description="Alias para búsqueda"),
    pagina: int = Query(1, ge=1),
    por_pagina: int = Query(20, ge=1, le=100),
    limit: Optional[int] = Query(None, ge=1, le=100, description="Alias para por_pagina"),
    solo_activos: bool = Query(True),
    db: AsyncSession = Depends(get_db),
    usuario=Depends(get_current_user),
):
    """
    Lista de pacientes con búsqueda robusta en tiempo real y paginación.
    Permite buscar simultáneamente por:
    - Nombres o apellidos (con o sin acentos)
    - Nombre completo ("María Salazar" o "Salazar María")
    - Cédula de identidad (con puntos, sin puntos, o prefijos)
    - Número de expediente (EXP-YYYY-NNNN, años o fragmentos)
    """
    query = select(Paciente)

    raw_busqueda = busqueda if isinstance(busqueda, str) else None
    raw_q = q if isinstance(q, str) else None
    termino_busqueda = (raw_busqueda or raw_q or "").strip()

    if solo_activos is True or solo_activos == 1:
        query = query.where(Paciente.activo == True)

    if termino_busqueda:
        termino_norm = _normalizar_texto(termino_busqueda)
        termino_like = f"%{termino_norm}%"
        termino_orig_like = f"%{termino_busqueda.lower()}%"

        # Extraer solo dígitos para la cédula
        digitos = re.sub(r"\D", "", termino_busqueda)
        digitos_like = f"%{digitos}%" if digitos else None

        # Extraer alfanumérico para el expediente (ej: EXP20260001)
        alfanumerico = re.sub(r"[^\w]", "", termino_busqueda).lower()
        alfanumerico_like = f"%{alfanumerico}%" if alfanumerico else None

        condiciones_or = [
            # Búsqueda por número de expediente directo
            func.lower(Paciente.nro_expediente).like(termino_orig_like),
            # Búsqueda por expediente sin guiones ni espacios
            func.lower(func.replace(func.replace(Paciente.nro_expediente, "-", ""), " ", "")).like(termino_orig_like),
            # Búsqueda por cédula directa
            func.lower(Paciente.cedula_identidad).like(termino_orig_like),
            # Búsqueda por nombre o apellido con soporte unaccent
            func.unaccent(func.lower(Paciente.nombres)).like(termino_like),
            func.unaccent(func.lower(Paciente.apellidos)).like(termino_like),
            # Búsqueda por nombre completo compuesto (ambos órdenes)
            func.unaccent(func.lower(func.concat(Paciente.nombres, " ", Paciente.apellidos))).like(termino_like),
            func.unaccent(func.lower(func.concat(Paciente.apellidos, " ", Paciente.nombres))).like(termino_like),
        ]

        if alfanumerico_like:
            condiciones_or.append(
                func.lower(func.replace(func.replace(Paciente.nro_expediente, "-", ""), " ", "")).like(alfanumerico_like)
            )

        if digitos_like and len(digitos) >= 1:
            condiciones_or.append(
                func.replace(func.replace(Paciente.cedula_identidad, ".", ""), "-", "").like(digitos_like)
            )

        # Si son varias palabras, buscar que todas coincidan en nombre o apellido
        palabras = [p for p in re.split(r"\s+", termino_busqueda) if len(p) >= 2]
        if len(palabras) > 1:
            condiciones_palabras = []
            for pal in palabras:
                pal_norm = f"%{_normalizar_texto(pal)}%"
                condiciones_palabras.append(
                    or_(
                        func.unaccent(func.lower(Paciente.nombres)).like(pal_norm),
                        func.unaccent(func.lower(Paciente.apellidos)).like(pal_norm),
                    )
                )
            condiciones_or.append(and_(*condiciones_palabras))

        query = query.where(or_(*condiciones_or))

    pagina_val = pagina if isinstance(pagina, int) and pagina >= 1 else 1
    por_pagina_val = por_pagina if isinstance(por_pagina, int) and por_pagina >= 1 else 20
    limit_val = limit if isinstance(limit, int) and limit >= 1 else None
    limite = limit_val if limit_val is not None else por_pagina_val

    # Contar total
    count_result = await db.execute(select(func.count()).select_from(query.subquery()))
    total = count_result.scalar() or 0

    # Paginación
    offset = (pagina_val - 1) * limite
    query = query.order_by(Paciente.apellidos, Paciente.nombres).offset(offset).limit(limite)
    result = await db.execute(query)
    pacientes = result.scalars().all()

    return {
        "pacientes": pacientes,
        "total": total,
        "pagina": pagina_val,
        "por_pagina": limite,
        "total_paginas": (total + limite - 1) // limite if limite > 0 else 1,
    }


@router.get(
    "/verificar-cedula/{cedula}",
    summary="Verificar si una cédula ya está registrada",
)
async def verificar_cedula(
    cedula: str,
    db: AsyncSession = Depends(get_db),
    usuario=Depends(get_current_user),
):
    """
    Verifica en tiempo real si una cédula ya existe en la base de datos.
    Normaliza la cédula para ignorar puntos, guiones y caracteres no numéricos.
    Retorna los datos clave del paciente si existe, o existe=False.
    """
    cedula_limpia = re.sub(r"\D", "", cedula)
    if not cedula_limpia and not cedula.strip():
        return {"existe": False}

    condiciones = [Paciente.cedula_identidad == cedula.strip()]
    if cedula_limpia:
        condiciones.append(
            func.replace(func.replace(Paciente.cedula_identidad, ".", ""), "-", "") == cedula_limpia
        )

    query = select(Paciente).where(or_(*condiciones))
    res = await db.execute(query)
    paciente = res.scalar_one_or_none()

    if paciente:
        return {
            "existe": True,
            "paciente": {
                "id_paciente": str(paciente.id),
                "nro_expediente": paciente.nro_expediente,
                "nombres": paciente.nombres,
                "apellidos": paciente.apellidos,
                "nombre_completo": f"{paciente.nombres} {paciente.apellidos}",
                "cedula_identidad": paciente.cedula_identidad,
                "tipo_documento": paciente.tipo_documento,
                "activo": paciente.activo,
            },
        }
    return {"existe": False}


@router.get(
    "/{id_paciente}",
    response_model=PacienteResponse,
    summary="Obtener expediente de paciente",
)
async def obtener_paciente(
    id_paciente: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    usuario=Depends(get_current_user),
):
    paciente = await _get_paciente_o_404(id_paciente, db)
    return paciente


@router.put(
    "/{id_paciente}",
    response_model=PacienteResponse,
    summary="Actualizar datos del paciente",
)
async def actualizar_paciente(
    id_paciente: uuid.UUID,
    datos: PacienteUpdate,
    db: AsyncSession = Depends(get_db),
    usuario=Depends(require_roles("ARQUITECTO_SISTEMA", "MEDICO_MASTOLOGIA", "MEDICO_CIRUGIA", "MEDICO_GINECO_OBSTETRICIA")),
):
    paciente = await _get_paciente_o_404(id_paciente, db)
    for campo, valor in datos.model_dump(exclude_unset=True).items():
        setattr(paciente, campo, valor)
    await db.flush()
    logger.info(f"Paciente {paciente.nro_expediente} actualizado por {usuario.id}")
    return paciente


@router.patch(
    "/{id_paciente}/desactivar",
    summary="Desactivar expediente (soft delete)",
)
async def desactivar_paciente(
    id_paciente: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    usuario=Depends(require_roles("ARQUITECTO_SISTEMA")),
):
    """
    Desactivación lógica del expediente.
    Los datos NUNCA se eliminan físicamente en un sistema médico.
    """
    paciente = await _get_paciente_o_404(id_paciente, db)
    paciente.activo = False
    await db.flush()
    logger.warning(f"Paciente {paciente.nro_expediente} DESACTIVADO por {usuario.id}")
    return {"mensaje": f"Expediente {paciente.nro_expediente} desactivado correctamente"}


@router.get(
    "/{id_paciente}/historial",
    summary="Historial clínico completo del paciente",
)
async def historial_paciente(
    id_paciente: uuid.UUID,
    especialidad: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    usuario=Depends(get_current_user),
):
    """Retorna todas las consultas del paciente ordenadas cronológicamente."""
    from app.models.models import Consulta
    paciente = await _get_paciente_o_404(id_paciente, db)

    query = (
        select(Consulta)
        .where(Consulta.id_paciente == id_paciente, Consulta.activa == True)
        .order_by(Consulta.fecha_consulta.desc())
    )
    if especialidad:
        query = query.where(Consulta.especialidad == especialidad)

    result = await db.execute(query)
    consultas = result.scalars().all()

    return {
        "paciente": {"nombre": paciente.nombre_completo, "expediente": paciente.nro_expediente},
        "total_consultas": len(consultas),
        "consultas": consultas,
    }


# ── Helpers privados ──────────────────────────────────────────
async def _get_paciente_o_404(id_paciente: uuid.UUID, db: AsyncSession) -> Paciente:
    result = await db.execute(select(Paciente).where(Paciente.id == id_paciente))
    paciente = result.scalar_one_or_none()
    if not paciente:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No se encontró el paciente con ID {id_paciente}"
        )
    return paciente


async def _generar_nro_expediente(db: AsyncSession) -> str:
    """Genera EXP-YYYY-NNNN único y seguro."""
    from datetime import date
    year = date.today().year
    result = await db.execute(
        text("SELECT COUNT(*) FROM pacientes WHERE nro_expediente LIKE :patron"),
        {"patron": f"EXP-{year}-%"}
    )
    count = result.scalar() + 1
    return f"EXP-{year}-{count:04d}"
