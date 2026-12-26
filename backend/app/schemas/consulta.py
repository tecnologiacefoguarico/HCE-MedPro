# ═══════════════════════════════════════════════════════════
# app/schemas/consulta.py — Esquemas Pydantic de Consultas
# HCE-MedPro v2.0
#
# Estructura 3 capas (Ley del Expediente Único):
#   ConsultaBase      → tabla consultas
#   ConsultaMastologia → tabla consultas_mastologia (JOIN)
#   ConsultaCirugia   → tabla consultas_cirugia_general (JOIN)
# ═══════════════════════════════════════════════════════════
from __future__ import annotations

from pydantic import BaseModel, Field, field_validator, model_validator
from datetime import datetime, date
from typing import Optional, List, Any
import uuid


# ═══════════════════════════════════════════════════════════
# ── Esquemas auxiliares reutilizables ────────────────────
# ═══════════════════════════════════════════════════════════

class DiagnosticoCIE10(BaseModel):
    """Representación de un diagnóstico con código CIE-10."""
    codigo: str = Field(..., examples=["C50.9"], description="Código CIE-10")
    descripcion: str = Field(..., examples=["Tumor maligno de mama, sin especificación"])
    principal: bool = Field(default=False, description="True = diagnóstico principal")


class MedicamentoOrden(BaseModel):
    """Medicamento prescrito en la consulta."""
    nombre: str = Field(..., examples=["Tamoxifeno"])
    dosis: str = Field(..., examples=["20mg"])
    frecuencia: str = Field(..., examples=["1 vez al día"])
    duracion: str = Field(..., examples=["6 meses"])
    via: str = Field(default="VO", examples=["VO", "IV", "IM", "SC", "Tópico"])


class EstudioSolicitado(BaseModel):
    """Estudio diagnóstico o de laboratorio solicitado."""
    tipo: str = Field(..., examples=["Mamografía bilateral", "Biopsia core"])
    descripcion: Optional[str] = None
    urgente: bool = False


# ═══════════════════════════════════════════════════════════
# ── CAPA 2: Consulta BASE ────────────────────────────────
# ═══════════════════════════════════════════════════════════

class ConsultaBaseCreate(BaseModel):
    """Campos comunes a toda consulta, independiente de la especialidad."""
    id_paciente: uuid.UUID
    fecha_consulta: datetime
    especialidad: str = Field(
        ...,
        pattern="^(Mastología|Cirugía General|Ginecología y Obstetricia)$",
        description="Especialidad de la consulta",
    )
    tipo_consulta: str = Field(
        default="Primera Vez",
        pattern="^(Primera Vez|Control|Urgencia|Seguimiento|Preoperatorio|Postoperatorio)$",
    )
    motivo_consulta: str = Field(
        ...,
        min_length=10,
        max_length=2000,
        description="Motivo de consulta (anamnesis breve)",
    )


class ConsultaBaseResponse(BaseModel):
    """Respuesta de la consulta base (sin datos de especialidad)."""
    id: uuid.UUID
    id_paciente: uuid.UUID
    id_medico: uuid.UUID
    fecha_consulta: datetime
    especialidad: str
    tipo_consulta: str
    motivo_consulta: str
    informe_generado: Optional[str] = None
    informe_firmado: bool
    activa: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# ═══════════════════════════════════════════════════════════
# ── CAPA 3A: Mastología ──────────────────────────────────
# ═══════════════════════════════════════════════════════════

class ConsultaMastologiaCreate(ConsultaBaseCreate):
    """
    Esquema completo para crear una consulta de Mastología.
    Incluye los datos de la capa base (consulta) y los datos
    específicos de la capa de especialización (mastología).

    FLUJO: Se crea atómicamente en 1 transacción:
      1. INSERT en tabla `consultas`
      2. INSERT en tabla `consultas_mastologia`
    """
    # Sobreescribir especialidad con valor fijo
    especialidad: str = Field(default="Mastología", pattern="^Mastología$")

    # ── Antecedentes gineco-obstétricos ─────────────────
    menarquia: Optional[int] = Field(None, ge=8, le=20, description="Edad en años")
    gesta: Optional[int] = Field(None, ge=0, le=20)
    para: Optional[int] = Field(None, ge=0, le=20)
    abortos: Optional[int] = Field(None, ge=0, le=20)
    cesareas: Optional[int] = Field(None, ge=0, le=20)
    menopausia: Optional[bool] = None
    edad_menopausia: Optional[int] = Field(None, ge=35, le=70)
    lactancia: Optional[bool] = None
    meses_lactancia: Optional[int] = Field(None, ge=0, le=120)
    uso_anticonceptivos: Optional[bool] = None
    tipo_anticonceptivo: Optional[str] = Field(None, max_length=200)
    terapia_hormonal: Optional[bool] = None

    # ── Antecedentes oncológicos familiares ───────────────────
    cancer_mama_familiar: Optional[bool] = Field(None, description="Cáncer de mama en familiares de 1.º y 2.º grado")
    parentesco_edad_cancer_mama: Optional[str] = Field(None, max_length=1000, description="Parentesco y edad al diagnóstico")
    cancer_ovario_pancreas_prostata_familiar: Optional[bool] = Field(None, description="Cáncer de ovario, páncreas o próstata en la familia")

    # ── Enfermedad actual ───────────────────────────────
    enfermedad_actual: Optional[str] = Field(None, max_length=5000, description="Evolución de la enfermedad actual")

    # ── Mastograma interactivo (estructura JSON libre) ──
    mastograma_data: Optional[dict[str, Any]] = Field(
        None,
        description="JSON con datos completos del mastograma interactivo"
    )

    # ── Estudios Complementarios y Exámenes Especiales ───
    eco_mamario: Optional[str] = Field(None, max_length=5000, description="Hallazgos observados en eco mamario")
    mamografia: Optional[str] = Field(None, max_length=5000, description="Hallazgos observados en mamografía")

    # ── Clasificación BI-RADS (ACR) ─────────────────────
    birads_derecha: Optional[str] = Field(
        None,
        pattern="^(0|1|2|3|4A|4B|4C|5|6)$",
        description="Categoría BI-RADS mama derecha (ACR)",
    )
    birads_izquierda: Optional[str] = Field(
        None,
        pattern="^(0|1|2|3|4A|4B|4C|5|6)$",
        description="Categoría BI-RADS mama izquierda (ACR)",
    )
    justificacion_birads: Optional[str] = Field(None, max_length=2000)
    nota_adicional_birads: Optional[str] = Field(None, max_length=3000, description="Nota adicional de la clasificación BI-RADS")

    # ── Estadificación TNM (AJCC 8va edición) ───────────
    tnm_t: Optional[str] = Field(None, max_length=10, examples=["T1c", "T2", "Tis"])
    tnm_n: Optional[str] = Field(None, max_length=10, examples=["N0", "N1mi", "N2"])
    tnm_m: Optional[str] = Field(None, max_length=5, examples=["M0", "M1"])
    estadio_clinico: Optional[str] = Field(None, max_length=50)

    # ── Inmunohistoquímica (JSON) ────────────────────────
    inmunohistoquimica: Optional[dict[str, Any]] = Field(
        None,
        description="RE, RP, HER2, Ki-67, Grado histológico"
    )

    # Diagnósticos CIE-10 eliminados — se gestiona en plan de manejo

    # ── Plan de manejo ──────────────────────────────────
    plan_manejo: Optional[str] = Field(None, max_length=3000)
    proxima_cita_dias: Optional[int] = Field(None, ge=1, le=730)
    notas_dictado: Optional[str] = Field(None, max_length=2000)
    transcripcion_ia: Optional[dict[str, Any]] = Field(None)
    medicamentos: Optional[List[MedicamentoOrden]] = None
    estudios_solicitados: Optional[List[EstudioSolicitado]] = None

    @field_validator("birads_derecha", "birads_izquierda", mode="before")
    @classmethod
    def validar_birads(cls, v: Any) -> Optional[str]:
        """Normaliza el BI-RADS a mayúsculas para aceptar '4a', '4A', etc."""
        if v is not None:
            return str(v).upper()
        return v

    @model_validator(mode="after")
    def validar_consistencia_tnm(self) -> "ConsultaMastologiaCreate":
        """Si hay TNM_T, debe haber al menos TNM_N para completar la estadificación."""
        if self.tnm_t and not self.tnm_n:
            # No es error crítico, pero se advierte en log
            pass
        return self


class ConsultaMastologiaUpdate(BaseModel):
    """Esquema para actualizar una consulta de Mastología (PATCH parcial)."""
    motivo_consulta: Optional[str] = Field(None, min_length=10, max_length=2000)
    tipo_consulta: Optional[str] = None
    menarquia: Optional[int] = None
    gesta: Optional[int] = None
    para: Optional[int] = None
    abortos: Optional[int] = None
    cesareas: Optional[int] = None
    menopausia: Optional[bool] = None
    edad_menopausia: Optional[int] = None
    lactancia: Optional[bool] = None
    meses_lactancia: Optional[int] = None
    uso_anticonceptivos: Optional[bool] = None
    tipo_anticonceptivo: Optional[str] = None
    terapia_hormonal: Optional[bool] = None
    cancer_mama_familiar: Optional[bool] = None
    parentesco_edad_cancer_mama: Optional[str] = None
    cancer_ovario_pancreas_prostata_familiar: Optional[bool] = None
    enfermedad_actual: Optional[str] = None
    mastograma_data: Optional[dict[str, Any]] = None
    eco_mamario: Optional[str] = None
    mamografia: Optional[str] = None
    birads_derecha: Optional[str] = None
    birads_izquierda: Optional[str] = None
    justificacion_birads: Optional[str] = None
    nota_adicional_birads: Optional[str] = None
    tnm_t: Optional[str] = None
    tnm_n: Optional[str] = None
    tnm_m: Optional[str] = None
    estadio_clinico: Optional[str] = None
    inmunohistoquimica: Optional[dict[str, Any]] = None
    plan_manejo: Optional[str] = None
    proxima_cita_dias: Optional[int] = None
    notas_dictado: Optional[str] = None
    transcripcion_ia: Optional[dict[str, Any]] = None
    medicamentos: Optional[List[MedicamentoOrden]] = None
    estudios_solicitados: Optional[List[EstudioSolicitado]] = None


class ConsultaMastologiaResponse(ConsultaBaseResponse):
    """Respuesta completa de Mastología (Capa 2 + Capa 3 unificadas)."""
    # Datos específicos de Mastología
    menarquia: Optional[int] = None
    gesta: Optional[int] = None
    para: Optional[int] = None
    abortos: Optional[int] = None
    cesareas: Optional[int] = None
    menopausia: Optional[bool] = None
    edad_menopausia: Optional[int] = None
    lactancia: Optional[bool] = None
    meses_lactancia: Optional[int] = None
    uso_anticonceptivos: Optional[bool] = None
    tipo_anticonceptivo: Optional[str] = None
    terapia_hormonal: Optional[bool] = None
    cancer_mama_familiar: Optional[bool] = None
    parentesco_edad_cancer_mama: Optional[str] = None
    cancer_ovario_pancreas_prostata_familiar: Optional[bool] = None
    enfermedad_actual: Optional[str] = None
    mastograma_data: Optional[dict[str, Any]] = None
    eco_mamario: Optional[str] = None
    mamografia: Optional[str] = None
    birads_derecha: Optional[str] = None
    birads_izquierda: Optional[str] = None
    justificacion_birads: Optional[str] = None
    nota_adicional_birads: Optional[str] = None
    tnm_t: Optional[str] = None
    tnm_n: Optional[str] = None
    tnm_m: Optional[str] = None
    estadio_clinico: Optional[str] = None
    inmunohistoquimica: Optional[dict[str, Any]] = None
    plan_manejo: Optional[str] = None
    proxima_cita_dias: Optional[int] = None
    notas_dictado: Optional[str] = None
    transcripcion_ia: Optional[dict[str, Any]] = None
    medicamentos: Optional[list[dict]] = None
    estudios_solicitados: Optional[list[dict]] = None
    id_detalle_mastologia: Optional[uuid.UUID] = None


# ═══════════════════════════════════════════════════════════
# ── CAPA 3B: Cirugía General ─────────────────────────────
# ═══════════════════════════════════════════════════════════

class ConsultaCirugiaCreate(ConsultaBaseCreate):
    """
    Esquema completo para crear una consulta de Cirugía General.
    Incluye los datos de la capa base (consulta) y los datos
    específicos de la capa de especialización (cirugía).

    FLUJO ATÓMICO:
      1. INSERT en tabla `consultas`
      2. INSERT en tabla `consultas_cirugia_general`
    """
    especialidad: str = Field(default="Cirugía General", pattern="^Cirugía General$")
    enfermedad_actual: Optional[str] = Field(None, max_length=5000)
    antecedentes: Optional[dict[str, Any]] = Field(None, description="Antecedentes patológicos, no patológicos y familiares")

    # ── Signos vitales ──────────────────────────────────
    presion_arterial: Optional[str] = Field(
        None, pattern=r"^\d{2,3}\/\d{2,3}$", examples=["120/80"]
    )
    frecuencia_cardiaca: Optional[int] = Field(None, ge=30, le=250)
    frecuencia_respiratoria: Optional[int] = Field(None, ge=8, le=50)
    temperatura: Optional[float] = Field(None, ge=34.0, le=42.0)
    saturacion_o2: Optional[float] = Field(None, ge=50.0, le=100.0)
    peso_kg: Optional[float] = Field(None, ge=2.0, le=500.0)
    talla_cm: Optional[float] = Field(None, ge=30.0, le=250.0)

    # ── Escala ASA (American Society of Anesthesiologists) ──
    asa: Optional[str] = Field(
        None,
        pattern="^ASA (I|II|III|IV|V|VI)$",
        description="Clasificación ASA de riesgo anestésico",
        examples=["ASA II", "ASA III"],
    )
    justificacion_asa: Optional[str] = Field(None, max_length=1000)

    # ── Índice de Charlson (multimorbilidad) ────────────
    charlson_score: Optional[int] = Field(None, ge=0, le=37)
    charlson_comorbilidades: Optional[List[str]] = Field(
        None,
        description="Lista de comorbilidades seleccionadas para el cálculo de Charlson"
    )
    charlson_mortalidad_10a: Optional[str] = Field(
        None, max_length=20,
        description="Mortalidad estimada a 10 años según puntuación Charlson"
    )

    # ── Examen abdominal (JSON estructurado) ────────────
    examen_abdominal: Optional[dict[str, Any]] = Field(
        None,
        description="Hallazgos del examen físico abdominal (JSON)"
    )

    # ── Estudios complementarios (JSON estructurado) ────
    estudios_complementarios: Optional[dict[str, Any]] = Field(
        None,
        description="Estudios de imagenología, hallazgos y pruebas especiales"
    )

    # ── Procedimiento quirúrgico ─────────────────────────
    procedimiento_planeado: Optional[str] = Field(None, max_length=500)
    consentimiento_firmado: bool = Field(default=False)
    tecnica_anestesia: Optional[str] = Field(None, max_length=50)
    tiempo_quirurgico_min: Optional[int] = Field(None, ge=5, le=720)

    # ── Diagnósticos y plan ─────────────────────────────
    diagnosticos: Optional[List[DiagnosticoCIE10]] = None
    plan_manejo: Optional[str] = Field(None, max_length=3000)
    medicamentos: Optional[List[MedicamentoOrden]] = None
    proxima_cita_dias: Optional[int] = Field(None, ge=1, le=730)
    informacion_adicional: Optional[str] = Field(None, max_length=5000)
    notas_dictado: Optional[str] = Field(None, max_length=2000)
    transcripcion_ia: Optional[dict[str, Any]] = Field(None)

    @field_validator("asa", mode="before")
    @classmethod
    def normalizar_asa(cls, v: Any) -> Optional[str]:
        """Normaliza la entrada ASA: acepta 'I', 'II', 'ASA I', 'ASA II', etc."""
        if v is None:
            return None
        s = str(v).strip().upper()
        if not s.startswith("ASA"):
            s = f"ASA {s}"
        return s

    @model_validator(mode="after")
    def validar_peso_talla_asa(self) -> "ConsultaCirugiaCreate":
        """
        Advertencia clínica: Si ASA ≥ III, se recomienda justificación.
        """
        return self


class ConsultaCirugiaUpdate(BaseModel):
    """Esquema para actualizar una consulta de Cirugía General (PATCH parcial)."""
    motivo_consulta: Optional[str] = Field(None, min_length=10, max_length=2000)
    enfermedad_actual: Optional[str] = None
    antecedentes: Optional[dict[str, Any]] = None
    tipo_consulta: Optional[str] = None
    presion_arterial: Optional[str] = None
    frecuencia_cardiaca: Optional[int] = None
    frecuencia_respiratoria: Optional[int] = None
    temperatura: Optional[float] = None
    saturacion_o2: Optional[float] = None
    peso_kg: Optional[float] = None
    talla_cm: Optional[float] = None
    asa: Optional[str] = None
    justificacion_asa: Optional[str] = None
    charlson_score: Optional[int] = None
    charlson_comorbilidades: Optional[List[str]] = None
    charlson_mortalidad_10a: Optional[str] = None
    examen_abdominal: Optional[dict[str, Any]] = None
    estudios_complementarios: Optional[dict[str, Any]] = None
    procedimiento_planeado: Optional[str] = None
    consentimiento_firmado: Optional[bool] = None
    tecnica_anestesia: Optional[str] = None
    tiempo_quirurgico_min: Optional[int] = None
    diagnosticos: Optional[List[DiagnosticoCIE10]] = None
    plan_manejo: Optional[str] = None
    informacion_adicional: Optional[str] = None



class ConsultaCirugiaResponse(ConsultaBaseResponse):
    """Respuesta completa de Cirugía General (Capa 2 + Capa 3 unificadas)."""
    enfermedad_actual: Optional[str] = None
    antecedentes: Optional[dict[str, Any]] = None
    presion_arterial: Optional[str] = None
    frecuencia_cardiaca: Optional[int] = None
    frecuencia_respiratoria: Optional[int] = None
    temperatura: Optional[float] = None
    saturacion_o2: Optional[float] = None
    peso_kg: Optional[float] = None
    talla_cm: Optional[float] = None
    imc: Optional[float] = None
    asa: Optional[str] = None
    justificacion_asa: Optional[str] = None
    charlson_score: Optional[int] = None
    charlson_comorbilidades: Optional[list[str]] = None
    charlson_mortalidad_10a: Optional[str] = None
    examen_abdominal: Optional[dict[str, Any]] = None
    estudios_complementarios: Optional[dict[str, Any]] = None
    procedimiento_planeado: Optional[str] = None
    consentimiento_firmado: bool = False
    tecnica_anestesia: Optional[str] = None
    tiempo_quirurgico_min: Optional[int] = None
    diagnosticos: Optional[list[dict]] = None
    plan_manejo: Optional[str] = None
    medicamentos: Optional[list[dict]] = None
    proxima_cita_dias: Optional[int] = None
    informacion_adicional: Optional[str] = None
    notas_dictado: Optional[str] = None
    transcripcion_ia: Optional[dict[str, Any]] = None
    id_detalle_cirugia: Optional[uuid.UUID] = None


# ═══════════════════════════════════════════════════════════
# ── Esquemas de firma digital del informe ────────────────
# ═══════════════════════════════════════════════════════════

class FirmarInformeRequest(BaseModel):
    """Solicitud para firmar y cerrar un informe médico."""
    informe_final: str = Field(
        ...,
        min_length=50,
        description="Texto completo del informe médico final antes de firmar",
    )
    confirmacion: bool = Field(
        ...,
        description="El médico debe confirmar explícitamente la firma (true)",
    )

    @field_validator("confirmacion")
    @classmethod
    def debe_confirmar(cls, v: bool) -> bool:
        if not v:
            raise ValueError(
                "Debe confirmar explícitamente la firma del informe. "
                "Este acto es irreversible."
            )
        return v


class InformeFirmadoResponse(BaseModel):
    """Respuesta después de firmar un informe."""
    id_consulta: uuid.UUID
    informe_firmado: bool
    firmado_por: str
    firmado_en: datetime
    mensaje: str


# ═══════════════════════════════════════════════════════════
# ── CAPA 3C: Ginecología y Obstetricia ────────────────────
# ═══════════════════════════════════════════════════════════

class ConsultaGinecologiaCreate(ConsultaBaseCreate):
    """
    Esquema completo para crear una consulta de Ginecología y Obstetricia.
    Sigue el formato de Historia Clínica `docs/HCGinecologia y Obstetricia.md`.

    Flujo atómico en 1 transacción:
      1. INSERT en tabla `consultas`
      2. INSERT en tabla `consultas_ginecologia_obstetricia`
    """
    especialidad: str = Field(default="Ginecología y Obstetricia", pattern="^Ginecología y Obstetricia$")

    enfermedad_actual: Optional[str] = Field(None, max_length=4000)

    # ── 2.1 Antecedentes personales y quirúrgicos ─────────
    antecedentes_personales: Optional[dict[str, Any]] = None
    preferencia_abordaje_quirurgico: Optional[str] = Field(
        None,
        pattern="^(v-NOTES|Laparoscopia|Cirugía Robótica|Minilaparotomía)$",
        description="Preferencia de abordaje quirúrgico (Evidencia SEGO 2026)",
    )
    hl7_fhir_compatible: Optional[bool] = None

    # ── 2.2 Gineco-obstétricos (Fórmula Obstétrica Pro) ────
    gesta: Optional[int] = Field(None, ge=0, le=25)
    para: Optional[int] = Field(None, ge=0, le=25)
    abortos: Optional[int] = Field(None, ge=0, le=25)
    cesareas: Optional[int] = Field(None, ge=0, le=25)
    hijos_vivos: Optional[int] = Field(None, ge=0, le=25)
    menarquia: Optional[int] = Field(None, ge=8, le=20, description="Edad de menarquía en años")
    ciclos_menstruales: Optional[str] = Field(None, max_length=200)
    fum: Optional[date] = Field(None, description="Fecha última menstruación")
    metodo_anticonceptivo: Optional[str] = Field(
        None,
        pattern="^(Implante subdérmico|DIU|Otro)$",
    )
    anticonceptivo_detalle: Optional[str] = Field(None, max_length=1000)
    vacunacion_vph: Optional[bool] = None
    dosis_vph: Optional[int] = Field(None, ge=0, le=3)
    citologia_vph_fecha: Optional[date] = None
    citologia_vph_hallazgo: Optional[str] = Field(None, max_length=2000)

    # ── 2.3 Sexología clínica (SEGO 2026) ──────────────────
    salud_sexual: Optional[dict[str, Any]] = None

    # ── 3.1 Signos vitales y nutrición ─────────────────────
    pa_sistolica: Optional[int] = Field(None, ge=60, le=250)
    pa_diastolica: Optional[int] = Field(None, ge=30, le=150)
    frecuencia_cardiaca: Optional[int] = Field(None, ge=30, le=220)
    peso_kg: Optional[float] = Field(None, ge=2.0, le=500.0)
    talla_cm: Optional[float] = Field(None, ge=30.0, le=250.0)
    estado_general: Optional[str] = Field(None, max_length=200)

    # ── 3.2 / 3.3 Examen físico ───────────────────────────
    examen_mamario: Optional[dict[str, Any]] = None
    examen_pelvico: Optional[dict[str, Any]] = None

    # ── 4.1 Ecografía y Doppler (SOCHOG/ACR) / Estudios ─────
    ecografia: Optional[dict[str, Any]] = None
    estudios_complementarios: Optional[dict[str, Any]] = None

    # ── 4.2 RM y estadificación FIGO ───────────────────────
    orads_mr_score: Optional[str] = Field(
        None, pattern="^(1|2|3|4|5)$", description="O-RADS MR Score (1-5)"
    )
    figo_invasion_miometrial: Optional[str] = Field(
        None, pattern="^(<50|>50)$", description="Invasión miometrial (estadificación FIGO)"
    )
    figo_invasion_estromal_cervical: Optional[bool] = None
    compatible_dicom: Optional[bool] = None

    # ── 4.3 Mapeo endometriosis y adenomiosis ──────────────
    endometriosis: Optional[dict[str, Any]] = None

    # ── 6.1 Diagnóstico / 6.2 Plan / 6.3 Prevención ───────
    diagnosticos: Optional[List[DiagnosticoCIE10]] = None
    plan_manejo: Optional[str] = Field(None, max_length=4000)
    medicamentos: Optional[List[MedicamentoOrden]] = None
    estudios_solicitados: Optional[List[EstudioSolicitado]] = None
    prevencion: Optional[dict[str, Any]] = None
    proxima_cita_dias: Optional[int] = Field(None, ge=1, le=730)

    @model_validator(mode="after")
    def validar_consistencia_gineco(self) -> "ConsultaGinecologiaCreate":
        """Validaciones clínicas de consistencia para Ginecología y Obstetricia."""
        # FIGO: si hay invasión estromal cervical, se recomienda documentar miometrial
        if self.figo_invasion_estromal_cervical is True and not self.figo_invasion_miometrial:
            pass  # advertencia no bloqueante
        return self


class ConsultaGinecologiaUpdate(BaseModel):
    """Esquema para actualizar una consulta de Ginecología y Obstetricia (PATCH parcial)."""
    motivo_consulta: Optional[str] = Field(None, min_length=10, max_length=2000)
    tipo_consulta: Optional[str] = None
    enfermedad_actual: Optional[str] = Field(None, max_length=4000)
    antecedentes_personales: Optional[dict[str, Any]] = None
    preferencia_abordaje_quirurgico: Optional[str] = None
    hl7_fhir_compatible: Optional[bool] = None
    gesta: Optional[int] = None
    para: Optional[int] = None
    abortos: Optional[int] = None
    cesareas: Optional[int] = None
    hijos_vivos: Optional[int] = None
    menarquia: Optional[int] = None
    ciclos_menstruales: Optional[str] = None
    fum: Optional[date] = None
    metodo_anticonceptivo: Optional[str] = None
    anticonceptivo_detalle: Optional[str] = None
    vacunacion_vph: Optional[bool] = None
    dosis_vph: Optional[int] = None
    citologia_vph_fecha: Optional[date] = None
    citologia_vph_hallazgo: Optional[str] = None
    salud_sexual: Optional[dict[str, Any]] = None
    pa_sistolica: Optional[int] = None
    pa_diastolica: Optional[int] = None
    frecuencia_cardiaca: Optional[int] = None
    peso_kg: Optional[float] = None
    talla_cm: Optional[float] = None
    estado_general: Optional[str] = None
    examen_mamario: Optional[dict[str, Any]] = None
    examen_pelvico: Optional[dict[str, Any]] = None
    ecografia: Optional[dict[str, Any]] = None
    estudios_complementarios: Optional[dict[str, Any]] = None
    orads_mr_score: Optional[str] = None
    figo_invasion_miometrial: Optional[str] = None
    figo_invasion_estromal_cervical: Optional[bool] = None
    compatible_dicom: Optional[bool] = None
    endometriosis: Optional[dict[str, Any]] = None
    diagnosticos: Optional[List[DiagnosticoCIE10]] = None
    plan_manejo: Optional[str] = None
    medicamentos: Optional[List[MedicamentoOrden]] = None
    estudios_solicitados: Optional[List[EstudioSolicitado]] = None
    prevencion: Optional[dict[str, Any]] = None
    proxima_cita_dias: Optional[int] = None


class ConsultaGinecologiaResponse(ConsultaBaseResponse):
    """Respuesta completa de Ginecología y Obstetricia (Capa 2 + Capa 3 unificadas)."""
    enfermedad_actual: Optional[str] = None
    antecedentes_personales: Optional[dict[str, Any]] = None
    preferencia_abordaje_quirurgico: Optional[str] = None
    hl7_fhir_compatible: Optional[bool] = None
    gesta: Optional[int] = None
    para: Optional[int] = None
    abortos: Optional[int] = None
    cesareas: Optional[int] = None
    hijos_vivos: Optional[int] = None
    menarquia: Optional[int] = None
    ciclos_menstruales: Optional[str] = None
    fum: Optional[date] = None
    metodo_anticonceptivo: Optional[str] = None
    anticonceptivo_detalle: Optional[str] = None
    vacunacion_vph: Optional[bool] = None
    dosis_vph: Optional[int] = None
    citologia_vph_fecha: Optional[date] = None
    citologia_vph_hallazgo: Optional[str] = None
    salud_sexual: Optional[dict[str, Any]] = None
    pa_sistolica: Optional[int] = None
    pa_diastolica: Optional[int] = None
    frecuencia_cardiaca: Optional[int] = None
    peso_kg: Optional[float] = None
    talla_cm: Optional[float] = None
    imc: Optional[float] = None
    estado_general: Optional[str] = None
    examen_mamario: Optional[dict[str, Any]] = None
    examen_pelvico: Optional[dict[str, Any]] = None
    ecografia: Optional[dict[str, Any]] = None
    estudios_complementarios: Optional[dict[str, Any]] = None
    orads_mr_score: Optional[str] = None
    figo_invasion_miometrial: Optional[str] = None
    figo_invasion_estromal_cervical: Optional[bool] = None
    compatible_dicom: Optional[bool] = None
    endometriosis: Optional[dict[str, Any]] = None
    notas_dictado: Optional[str] = None
    transcripcion_ia: Optional[dict[str, Any]] = None
    diagnosticos: Optional[list[dict]] = None
    plan_manejo: Optional[str] = None
    medicamentos: Optional[list[dict]] = None
    estudios_solicitados: Optional[list[dict]] = None
    prevencion: Optional[dict[str, Any]] = None
    proxima_cita_dias: Optional[int] = None
    id_detalle_ginecologia: Optional[uuid.UUID] = None
