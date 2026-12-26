# ═══════════════════════════════════════════════════════════
# app/models/paciente.py — Modelo de Paciente
# ═══════════════════════════════════════════════════════════
from __future__ import annotations
from sqlalchemy import String, Date, Boolean, Enum, Text, Index, event
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID
from datetime import date, datetime
from typing import TYPE_CHECKING
import uuid

from app.database import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.consulta import Consulta


class Paciente(Base, TimestampMixin):
    __tablename__ = "pacientes"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    nro_expediente: Mapped[str] = mapped_column(
        String(20), unique=True, nullable=False, index=True,
        comment="Número secuencial: EXP-YYYY-NNNN"
    )
    cedula_identidad: Mapped[str] = mapped_column(
        String(25), unique=True, nullable=False, index=True
    )
    tipo_documento: Mapped[str] = mapped_column(
        Enum("CC", "CE", "PA", "RC", "TI", name="tipo_documento_enum"), nullable=False
    )
    nombres: Mapped[str] = mapped_column(String(100), nullable=False)
    apellidos: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    fecha_nacimiento: Mapped[date] = mapped_column(Date, nullable=False)
    sexo: Mapped[str] = mapped_column(
        Enum("F", "M", "Otro", name="sexo_enum"), nullable=False
    )
    estado_civil: Mapped[str | None] = mapped_column(String(30), comment="Soltero/a, Casado/a, Divorciado/a, Viudo/a, Unión Libre")
    grupo_sanguineo: Mapped[str | None] = mapped_column(String(5))
    direccion: Mapped[str | None] = mapped_column(String(300))
    ocupacion: Mapped[str | None] = mapped_column(String(150))
    telefono: Mapped[str | None] = mapped_column(String(25))
    telefono_alt: Mapped[str | None] = mapped_column(String(25))
    correo: Mapped[str | None] = mapped_column(String(150), index=True)
    eps: Mapped[str | None] = mapped_column(String(200))
    regimen: Mapped[str] = mapped_column(
        Enum("Contributivo", "Subsidiado", "Particular", "Otro", name="regimen_enum"),
        nullable=False, default="Particular"
    )
    activo: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    observaciones: Mapped[str | None] = mapped_column(Text)

    # ── Relaciones ────────────────────────────────────────
    consultas: Mapped[list[Consulta]] = relationship(
        "Consulta",
        back_populates="paciente",
        order_by="Consulta.fecha_consulta.desc()",
        cascade="all, delete-orphan",
    )

    # ── Índices ───────────────────────────────────────────
    __table_args__ = (
        Index("idx_pac_nombre_completo", "apellidos", "nombres"),
        Index(
            "idx_pac_fulltext",
            "apellidos",
            "nombres",
            "cedula_identidad",
            postgresql_ops={"apellidos": "gin_trgm_ops"},
        ),
    )

    # ── Propiedades calculadas ────────────────────────────
    @property
    def edad(self) -> int:
        """Calcula la edad actual. NUNCA almacenar la edad."""
        today = date.today()
        return (
            today.year
            - self.fecha_nacimiento.year
            - (
                (today.month, today.day)
                < (self.fecha_nacimiento.month, self.fecha_nacimiento.day)
            )
        )

    @property
    def nombre_completo(self) -> str:
        return f"{self.apellidos.upper()}, {self.nombres}"

    def __repr__(self) -> str:
        return f"<Paciente {self.nro_expediente}: {self.nombre_completo}>"


# ═══════════════════════════════════════════════════════════
# app/models/consulta.py — Modelos de Consulta Base y Especializadas
# ═══════════════════════════════════════════════════════════
from sqlalchemy import String, Text, DateTime, Date, BigInteger, Boolean, ForeignKey, Enum as SAEnum, LargeBinary
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import datetime, date
from typing import Any
import uuid

from app.database import Base, TimestampMixin


class Consulta(Base, TimestampMixin):
    """
    Consulta base — raíz del expediente.
    Toda especialización se hace via JOIN.
    """
    __tablename__ = "consultas"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    id_paciente: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("pacientes.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    id_medico: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("usuarios.id", ondelete="RESTRICT"), nullable=False
    )
    fecha_consulta: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    especialidad: Mapped[str] = mapped_column(
        SAEnum("Mastología", "Cirugía General", "Ginecología y Obstetricia", name="especialidad_enum"), nullable=False
    )
    tipo_consulta: Mapped[str] = mapped_column(
        SAEnum("Primera Vez", "Control", "Urgencia", "Seguimiento", "Preoperatorio",
               "Postoperatorio", name="tipo_consulta_enum"),
        nullable=False, default="Primera Vez"
    )
    motivo_consulta: Mapped[str] = mapped_column(Text, nullable=False)
    informe_generado: Mapped[str | None] = mapped_column(Text)
    informe_firmado: Mapped[bool] = mapped_column(default=False)
    activa: Mapped[bool] = mapped_column(default=True)

    # ── Relaciones ────────────────────────────────────────
    paciente: Mapped[Paciente] = relationship("Paciente", back_populates="consultas")
    mastologia: Mapped[ConsultaMastologia | None] = relationship(
        "ConsultaMastologia", back_populates="consulta", uselist=False, cascade="all, delete-orphan"
    )
    cirugia: Mapped[ConsultaCirugiaGeneral | None] = relationship(
        "ConsultaCirugiaGeneral", back_populates="consulta", uselist=False, cascade="all, delete-orphan"
    )
    ginecologia: Mapped[ConsultaGinecologiaObstetricia | None] = relationship(
        "ConsultaGinecologiaObstetricia", back_populates="consulta", uselist=False, cascade="all, delete-orphan"
    )
    estudios_dicom: Mapped[list[EstudioDICOM]] = relationship(
        "EstudioDICOM", back_populates="consulta"
    )
    adjuntos: Mapped[list[AdjuntoConsulta]] = relationship(
        "AdjuntoConsulta", back_populates="consulta",
        order_by="AdjuntoConsulta.created_at.desc()", cascade="all, delete-orphan",
    )
    study_snapshots: Mapped[list[StudySnapshot]] = relationship(
        "StudySnapshot", back_populates="consulta",
        order_by="StudySnapshot.created_at.desc()", cascade="all, delete-orphan",
    )


class ConsultaMastologia(Base, TimestampMixin):
    """Datos específicos de Mastología."""
    __tablename__ = "consultas_mastologia"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    id_consulta: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("consultas.id", ondelete="CASCADE"), unique=True, nullable=False
    )

    # ── Gineco-obstétrico ─────────────────────────────────
    menarquia: Mapped[int | None] = mapped_column(comment="Edad de menarquía en años")
    gesta: Mapped[int | None] = mapped_column(default=0)
    para: Mapped[int | None] = mapped_column(default=0)
    abortos: Mapped[int | None] = mapped_column(default=0)
    cesareas: Mapped[int | None] = mapped_column(default=0)
    menopausia: Mapped[bool | None]
    edad_menopausia: Mapped[int | None]
    lactancia: Mapped[bool | None]
    meses_lactancia: Mapped[int | None]
    uso_anticonceptivos: Mapped[bool | None]
    tipo_anticonceptivo: Mapped[str | None] = mapped_column(String(200))
    terapia_hormonal: Mapped[bool | None]

    # ── Antecedentes oncológicos familiares ─────────────────
    cancer_mama_familiar: Mapped[bool | None] = mapped_column(comment="Cáncer de mama en familiares de 1.º y 2.º grado")
    parentesco_edad_cancer_mama: Mapped[str | None] = mapped_column(Text, comment="Parentesco y edad al diagnóstico")
    cancer_ovario_pancreas_prostata_familiar: Mapped[bool | None] = mapped_column(comment="Cáncer de ovario, páncreas o próstata en la familia")

    # ── Enfermedad actual ─────────────────────────────────
    enfermedad_actual: Mapped[str | None] = mapped_column(Text, comment="Evolución de la enfermedad actual")

    # ── Examen físico: mastograma (JSON) ──────────────────
    mastograma_data: Mapped[dict[str, Any] | None] = mapped_column(
        JSONB, comment="Datos completos del mastograma interactivo"
    )

    # ── Estudios Complementarios y Exámenes Especiales ─────
    eco_mamario: Mapped[str | None] = mapped_column(Text, comment="Hallazgos observados en eco mamario")
    mamografia: Mapped[str | None] = mapped_column(Text, comment="Hallazgos observados en mamografía")

    # ── Clasificación BI-RADS ─────────────────────────────
    birads_derecha: Mapped[str | None] = mapped_column(
        SAEnum("0","1","2","3","4A","4B","4C","5","6", name="birads_enum")
    )
    birads_izquierda: Mapped[str | None] = mapped_column(
        SAEnum("0","1","2","3","4A","4B","4C","5","6", name="birads_enum")
    )
    justificacion_birads: Mapped[str | None] = mapped_column(Text)
    nota_adicional_birads: Mapped[str | None] = mapped_column(Text, comment="Nota adicional BI-RADS")

    # ── TNM ───────────────────────────────────────────────
    tnm_t: Mapped[str | None] = mapped_column(String(10))
    tnm_n: Mapped[str | None] = mapped_column(String(10))
    tnm_m: Mapped[str | None] = mapped_column(String(5))
    estadio_clinico: Mapped[str | None] = mapped_column(String(50))

    # ── Inmunohistoquímica (JSON) ─────────────────────────
    inmunohistoquimica: Mapped[dict[str, Any] | None] = mapped_column(JSONB)

    # Diagnósticos CIE-10 eliminados — se gestiona en plan de manejo

    # ── Plan ──────────────────────────────────────────────
    plan_manejo: Mapped[str | None] = mapped_column(Text)
    proxima_cita_dias: Mapped[int | None]
    notas_dictado: Mapped[str | None] = mapped_column(Text)
    transcripcion_ia: Mapped[dict[str, Any] | None] = mapped_column(JSONB, comment="Estructura { texto_estructurado, campos_extraidos, modo, timestamp, idioma }")
    medicamentos: Mapped[list[dict] | None] = mapped_column(JSONB)
    estudios_solicitados: Mapped[list[dict] | None] = mapped_column(JSONB)

    # ── Relación ──────────────────────────────────────────
    consulta: Mapped[Consulta] = relationship("Consulta", back_populates="mastologia")


class ConsultaCirugiaGeneral(Base, TimestampMixin):
    """Datos específicos de Cirugía General."""
    __tablename__ = "consultas_cirugia_general"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    id_consulta: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("consultas.id", ondelete="CASCADE"), unique=True, nullable=False
    )

    # ── Signos vitales ────────────────────────────────────
    presion_arterial: Mapped[str | None] = mapped_column(String(20), comment="Ej: 120/80")
    frecuencia_cardiaca: Mapped[int | None]
    frecuencia_respiratoria: Mapped[int | None]
    temperatura: Mapped[float | None]
    saturacion_o2: Mapped[float | None]
    peso_kg: Mapped[float | None]
    talla_cm: Mapped[float | None]

    @property
    def imc(self) -> float | None:
        if self.peso_kg and self.talla_cm:
            return round(self.peso_kg / ((self.talla_cm / 100) ** 2), 1)
        return None

    # ── Escala ASA ────────────────────────────────────────
    asa: Mapped[str | None] = mapped_column(
        SAEnum("ASA I","ASA II","ASA III","ASA IV","ASA V","ASA VI", name="asa_enum")
    )
    justificacion_asa: Mapped[str | None] = mapped_column(Text)

    # ── Índice de Charlson ────────────────────────────────
    charlson_score: Mapped[int | None]
    charlson_comorbilidades: Mapped[list[str] | None] = mapped_column(JSONB)
    charlson_mortalidad_10a: Mapped[str | None] = mapped_column(String(20))

    # ── Enfermedad actual y Antecedentes ──────────────────
    enfermedad_actual: Mapped[str | None] = mapped_column(Text)
    antecedentes: Mapped[dict[str, Any] | None] = mapped_column(JSONB, comment="Antecedentes patológicos, no patológicos y familiares")

    # ── Examen abdominal (JSON) ───────────────────────────
    examen_abdominal: Mapped[dict[str, Any] | None] = mapped_column(JSONB)

    # ── Estudios complementarios (JSON) ───────────────────
    estudios_complementarios: Mapped[dict[str, Any] | None] = mapped_column(JSONB, comment="Estudios de imagenología, hallazgos y pruebas especiales")

    # ── Procedimiento ─────────────────────────────────────
    procedimiento_planeado: Mapped[str | None] = mapped_column(Text)
    consentimiento_firmado: Mapped[bool] = mapped_column(default=False)
    tecnica_anestesia: Mapped[str | None] = mapped_column(String(50))
    tiempo_quirurgico_min: Mapped[int | None]

    # ── Diagnósticos + plan ───────────────────────────────
    diagnosticos: Mapped[list[dict] | None] = mapped_column(JSONB)
    plan_manejo: Mapped[str | None] = mapped_column(Text)
    medicamentos: Mapped[list[dict] | None] = mapped_column(JSONB)
    proxima_cita_dias: Mapped[int | None]
    informacion_adicional: Mapped[str | None] = mapped_column(Text)
    notas_dictado: Mapped[str | None] = mapped_column(Text)
    transcripcion_ia: Mapped[dict[str, Any] | None] = mapped_column(JSONB, comment="Estructura { texto_estructurado, campos_extraidos, modo, timestamp, idioma }")

    # ── Relación ──────────────────────────────────────────
    consulta: Mapped[Consulta] = relationship("Consulta", back_populates="cirugia")


class ConsultaGinecologiaObstetricia(Base, TimestampMixin):
    """Datos específicos de Ginecología y Obstetricia."""
    __tablename__ = "consultas_ginecologia_obstetricia"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    id_consulta: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("consultas.id", ondelete="CASCADE"), unique=True, nullable=False
    )

    enfermedad_actual: Mapped[str | None] = mapped_column(Text)

    # ── 2.1 Antecedentes personales y quirúrgicos ────────────
    antecedentes_personales: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    preferencia_abordaje_quirurgico: Mapped[str | None] = mapped_column(
        SAEnum("v-NOTES", "Laparoscopia", "Cirugía Robótica", "Minilaparotomía",
               name="abordaje_quirurgico_gineco_enum")
    )
    hl7_fhir_compatible: Mapped[bool | None] = mapped_column(default=True)

    # ── 2.2 Gineco-obstétricos (Fórmula Obstétrica Pro) ──────
    gesta: Mapped[int | None] = mapped_column(default=0)
    para: Mapped[int | None] = mapped_column(default=0)
    abortos: Mapped[int | None] = mapped_column(default=0)
    cesareas: Mapped[int | None] = mapped_column(default=0)
    hijos_vivos: Mapped[int | None] = mapped_column(default=0)
    menarquia: Mapped[int | None]
    ciclos_menstruales: Mapped[str | None] = mapped_column(String(200))
    fum: Mapped[date | None] = mapped_column(Date, comment="Fecha última menstruación")
    metodo_anticonceptivo: Mapped[str | None] = mapped_column(
        SAEnum("Implante subdérmico", "DIU", "Otro", name="anticonceptivo_enum")
    )
    anticonceptivo_detalle: Mapped[str | None] = mapped_column(Text)
    vacunacion_vph: Mapped[bool | None]
    dosis_vph: Mapped[int | None]
    citologia_vph_fecha: Mapped[date | None]
    citologia_vph_hallazgo: Mapped[str | None] = mapped_column(Text)

    # ── 2.3 Sexología clínica (SEGO 2026) ─────────────────────
    salud_sexual: Mapped[dict[str, Any] | None] = mapped_column(JSONB)

    # ── 3.1 Signos vitales y nutrición ───────────────────────
    pa_sistolica: Mapped[int | None]
    pa_diastolica: Mapped[int | None]
    frecuencia_cardiaca: Mapped[int | None]
    peso_kg: Mapped[float | None]
    talla_cm: Mapped[float | None]
    estado_general: Mapped[str | None] = mapped_column(String(200))

    @property
    def imc(self) -> float | None:
        if self.peso_kg and self.talla_cm and self.talla_cm > 0:
            return round(self.peso_kg / (self.talla_cm / 100) ** 2, 1)
        return None

    # ── 3.2 / 3.3 Examen físico ──────────────────────────────
    examen_mamario: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    examen_pelvico: Mapped[dict[str, Any] | None] = mapped_column(JSONB)

    # ── 4.1 Ecografía y Doppler / Estudios Complementarios ──
    ecografia: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    estudios_complementarios: Mapped[dict[str, Any] | None] = mapped_column(JSONB)

    # ── 4.2 RM y estadificación FIGO ────────────────────────
    orads_mr_score: Mapped[str | None] = mapped_column(
        SAEnum("1", "2", "3", "4", "5", name="orads_mr_enum")
    )
    figo_invasion_miometrial: Mapped[str | None] = mapped_column(
        SAEnum("<50", ">50", name="figo_miometrial_enum")
    )
    figo_invasion_estromal_cervical: Mapped[bool | None]
    compatible_dicom: Mapped[bool | None] = mapped_column(default=True)

    # ── 4.3 Mapeo endometriosis y adenomiosis ───────────────
    endometriosis: Mapped[dict[str, Any] | None] = mapped_column(JSONB)

    # ── 5. Asistencia IA / notas no estructuradas ──────────
    notas_dictado: Mapped[str | None] = mapped_column(Text)
    transcripcion_ia: Mapped[dict[str, Any] | None] = mapped_column(
        JSONB, comment="Datos extraídos del dictado por voz a texto"
    )

    # ── 6.1 / 6.2 / 6.3 Diagnóstico, plan, prevención ──────
    diagnosticos: Mapped[list[dict] | None] = mapped_column(JSONB)
    plan_manejo: Mapped[str | None] = mapped_column(Text)
    medicamentos: Mapped[list[dict] | None] = mapped_column(JSONB)
    estudios_solicitados: Mapped[list[dict] | None] = mapped_column(JSONB)
    prevencion: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    proxima_cita_dias: Mapped[int | None]

    # ── Relación ────────────────────────────────────────────
    consulta: Mapped[Consulta] = relationship("Consulta", back_populates="ginecologia")


class EstudioDICOM(Base, TimestampMixin):
    """Vinculación de estudios DICOM (Orthanc) con consultas del HCE."""
    __tablename__ = "estudios_dicom"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    id_consulta: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("consultas.id", ondelete="CASCADE"), nullable=False, index=True
    )
    orthanc_study_id: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    study_instance_uid: Mapped[str] = mapped_column(String(200))
    modalidad: Mapped[str | None] = mapped_column(String(10), comment="MG, US, MR, CT, CR")
    descripcion_estudio: Mapped[str | None] = mapped_column(String(300))
    fecha_estudio: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    notas: Mapped[str | None] = mapped_column(Text)

    consulta: Mapped[Consulta] = relationship("Consulta", back_populates="estudios_dicom")


class AdjuntoConsulta(Base, TimestampMixin):
    """
    Archivo adjunto (imagen o imagenología) de una consulta.

    Transversal a todas las especialidades — asociado a consultas.id.
    Soporta imágenes (PNG, JPEG, WebP), PDFs y archivos .dcm sueltos.
    El binario se almacena dentro de PostgreSQL (on-premise, sin S3/NFS).
    """
    __tablename__ = "adjuntos_consulta"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    id_consulta: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("consultas.id", ondelete="CASCADE"), nullable=False, index=True
    )
    id_medico: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("usuarios.id", ondelete="RESTRICT"), nullable=False
    )

    # ── Identificación del archivo ───────────────────────
    nombre_original: Mapped[str] = mapped_column(String(255))
    mime_type: Mapped[str] = mapped_column(String(100), comment="image/png, image/jpeg, application/pdf, ...")
    categoria: Mapped[str] = mapped_column(
        SAEnum(
            "imagenologia", "fotografia_clinica", "colposcopia",
            "ecografia", "radiografia", "documento",
            "firma_consentimiento", "laboratorio", "otro",
            name="categoria_adjunto_enum",
        ),
        nullable=False,
        comment="Clasificación del adjunto para filtrado y normas de retención",
    )
    descripcion: Mapped[str | None] = mapped_column(String(500), comment="Descripción clínica del adjunto")

    # ── Contenido y storage ──────────────────────────────
    archivo_bin: Mapped[bytes] = mapped_column(LargeBinary, comment="Bytes del archivo (on-premise)")
    tamano_bytes: Mapped[int] = mapped_column(BigInteger, comment="Tamaño en bytes")
    checksum_sha256: Mapped[str] = mapped_column(String(64), comment="Hash para integridad")

    # ── Metadatos clínicos opcionales ────────────────────
    metadatos_clinicos: Mapped[dict[str, Any] | None] = mapped_column(
        JSONB, comment="Ej: {cuadrante, lateralidad, fecha_estudio} según categoría"
    )

    # ── Desactivación (jamás borrado físico) ─────────────
    activo: Mapped[bool] = mapped_column(Boolean, default=True)

    # ── Relación ──────────────────────────────────────────
    consulta: Mapped[Consulta] = relationship("Consulta", back_populates="adjuntos")


class StudySnapshot(Base, TimestampMixin):
    """
    Snapshot congelado de un estudio DICOM (Orthanc/OHIF) asociado a una consulta.
    Conserva metadatos + imagen preview opcional + hash SHA-256 de integridad
    para evidencia clínica e inclusión directa en los reportes PDF.
    """
    __tablename__ = "study_snapshots"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    id_consulta: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("consultas.id", ondelete="CASCADE"), nullable=False, index=True
    )
    id_estudio_dicom: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("estudios_dicom.id", ondelete="SET NULL"), nullable=True, index=True
    )
    id_medico: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("usuarios.id", ondelete="RESTRICT"), nullable=False
    )

    orthanc_study_id: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    study_instance_uid: Mapped[str | None] = mapped_column(String(200), nullable=True)
    orthanc_series_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    orthanc_instance_id: Mapped[str | None] = mapped_column(String(100), nullable=True)

    etiqueta: Mapped[str | None] = mapped_column(String(200), nullable=True)
    notas: Mapped[str | None] = mapped_column(Text, nullable=True)
    metadatos_estudio: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)

    imagen_bin: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)
    mime_type: Mapped[str] = mapped_column(String(100), default="image/png", nullable=False)
    tamano_bytes: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    checksum_sha256: Mapped[str] = mapped_column(
        String(64), nullable=False, comment="SHA-256 de imagen_bin o metadatos canónicos"
    )
    activo: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    consulta: Mapped[Consulta] = relationship("Consulta", back_populates="study_snapshots")
