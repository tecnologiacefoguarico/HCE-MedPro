"""Migracion 002 — Ginecología y Obstetricia + Adjuntos

Revision ID: 002_ginecologia_obstetricia
Revises: 001_initial_schema
Create Date: 2026-07-10

Porción Fase 4.1 — nuevo módulo de Ginecología y Obstetricia:
  - ALTER TYPE especialidad_enum ADD VALUE 'Ginecología y Obstetricia'
  - ALTER TYPE rol_usuario_enum ADD VALUE 'MEDICO_GINECO_OBSTETRICIA'
  - ALTER TYPE recurso_audit_enum ADD VALUE 'ginecologia_obstetricia'
  - CREATE TYPE abordaje_quirurgico_gineco_enum
  - CREATE TYPE anticonceptivo_enum
  - CREATE TYPE orads_mr_enum
  - CREATE TYPE figo_miometrial_enum
  - CREATE TABLE consultas_ginecologia_obstetricia
  - Trigger update_updated_at para la nueva tabla

Porción Fase 4.2 — nuevo subsistema de Adjuntos de Consulta:
  - ALTER TYPE accion_audit_enum ADD VALUE 'ADJUNTO_CREADO'
  - ALTER TYPE accion_audit_enum ADD VALUE 'ADJUNTO_DESCARGADO'
  - ALTER TYPE accion_audit_enum ADD VALUE 'ADJUNTO_ELIMINADO'
  - ALTER TYPE recurso_audit_enum ADD VALUE 'adjunto'
  - CREATE TYPE categoria_adjunto_enum
  - CREATE TABLE adjuntos_consulta
  - Índices idx_adj_consulta, idx_adj_medico
  - Trigger update_updated_at para la tabla de adjuntos

 NOTAS:
  - PostgreSQL no permite DROP de valores individuales de un ENUM tras
    ALTER TYPE ADD VALUE. El downgrade NO revierte los valores añadidos
    (documentado en PostgreSQL); dichos valores son superset y no rompen
    la BD. Solo se eliminan los nuevos TYPE y las nuevas tablas.
  - La porción de Voz (notas_dictado, transcripcion_ia en tablas existentes
    y acción DICTADO_TRANSCRITO) se incorporará en una migración posterior.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from alembic import op

# revision identifiers
revision: str = "002_ginecologia_obstetricia"
down_revision: Union[str, None] = "001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ── 1. Extensión de ENUMs existentes (ALTER TYPE ADD VALUE) ─────
    # PostgreSQL: ADD VALUE no puede correr dentro de una transacción en
    # versiones antiguas; Alembic envuelve upgrade en transacción por defecto.
    # Usamos op.execute directamente — Alembic gestiona el contexto adecuado.
    op.execute("ALTER TYPE especialidad_enum ADD VALUE IF NOT EXISTS 'Ginecología y Obstetricia'")
    op.execute("ALTER TYPE rol_usuario_enum ADD VALUE IF NOT EXISTS 'MEDICO_GINECO_OBSTETRICIA'")
    op.execute("ALTER TYPE recurso_audit_enum ADD VALUE IF NOT EXISTS 'ginecologia_obstetricia'")
    op.execute("ALTER TYPE recurso_audit_enum ADD VALUE IF NOT EXISTS 'adjunto'")
    op.execute("ALTER TYPE accion_audit_enum ADD VALUE IF NOT EXISTS 'ADJUNTO_CREADO'")
    op.execute("ALTER TYPE accion_audit_enum ADD VALUE IF NOT EXISTS 'ADJUNTO_DESCARGADO'")
    op.execute("ALTER TYPE accion_audit_enum ADD VALUE IF NOT EXISTS 'ADJUNTO_ELIMINADO'")

    # ── 2. Nuevos ENUMs específicos de Ginecología y Obstetricia ──
    # (se crean vía sa.Enum() en las columnas de la tabla abajo)

    # ── 3. Tabla consultas_ginecologia_obstetricia ────────────
    op.create_table(
        "consultas_ginecologia_obstetricia",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("id_consulta", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("enfermedad_actual", sa.Text(), nullable=True),
        # 2.1 Antecedentes personales y quirúrgicos
        sa.Column("antecedentes_personales", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column(
            "preferencia_abordaje_quirurgico",
            sa.Enum(
                "v-NOTES", "Laparoscopia", "Cirugía Robótica", "Minilaparotomía",
                name="abordaje_quirurgico_gineco_enum"
            ),
            nullable=True,
        ),
        sa.Column("hl7_fhir_compatible", sa.Boolean(), nullable=True, server_default=sa.text("true")),
        # 2.2 Gineco-obstétricos (Fórmula Obstétrica Pro)
        sa.Column("gesta", sa.Integer(), nullable=True, server_default=sa.text("0")),
        sa.Column("para", sa.Integer(), nullable=True, server_default=sa.text("0")),
        sa.Column("abortos", sa.Integer(), nullable=True, server_default=sa.text("0")),
        sa.Column("cesareas", sa.Integer(), nullable=True, server_default=sa.text("0")),
        sa.Column("hijos_vivos", sa.Integer(), nullable=True, server_default=sa.text("0")),
        sa.Column("menarquia", sa.Integer(), nullable=True),
        sa.Column("ciclos_menstruales", sa.String(200), nullable=True),
        sa.Column("fum", sa.Date(), nullable=True, comment="Fecha última menstruación"),
        sa.Column(
            "metodo_anticonceptivo",
            sa.Enum(
                "Implante subdérmico", "DIU", "Otro",
                name="anticonceptivo_enum"
            ),
            nullable=True,
        ),
        sa.Column("anticonceptivo_detalle", sa.Text(), nullable=True),
        sa.Column("vacunacion_vph", sa.Boolean(), nullable=True),
        sa.Column("dosis_vph", sa.Integer(), nullable=True),
        sa.Column("citologia_vph_fecha", sa.Date(), nullable=True),
        sa.Column("citologia_vph_hallazgo", sa.Text(), nullable=True),
        # 2.3 Sexología clínica
        sa.Column("salud_sexual", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        # 3.1 Signos vitales y nutrición
        sa.Column("pa_sistolica", sa.Integer(), nullable=True),
        sa.Column("pa_diastolica", sa.Integer(), nullable=True),
        sa.Column("frecuencia_cardiaca", sa.Integer(), nullable=True),
        sa.Column("peso_kg", sa.Float(), nullable=True),
        sa.Column("talla_cm", sa.Float(), nullable=True),
        sa.Column("estado_general", sa.String(200), nullable=True),
        # 3.2/3.3 Examen físico
        sa.Column("examen_mamario", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("examen_pelvico", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        # 4.1 Ecografía y Doppler
        sa.Column("ecografia", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        # 4.2 RM y estadificación FIGO
        sa.Column(
            "orads_mr_score",
            sa.Enum(
                "1", "2", "3", "4", "5",
                name="orads_mr_enum"
            ),
            nullable=True,
        ),
        sa.Column(
            "figo_invasion_miometrial",
            sa.Enum(
                "<50", ">50",
                name="figo_miometrial_enum"
            ),
            nullable=True,
        ),
        sa.Column("figo_invasion_estromal_cervical", sa.Boolean(), nullable=True),
        sa.Column("compatible_dicom", sa.Boolean(), nullable=True, server_default=sa.text("true")),
        # 4.3 Endometriosis y adenomiosis
        sa.Column("endometriosis", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        # 5. IA / notas no estructuradas (voz a texto — fase 4.3)
        sa.Column("notas_dictado", sa.Text(), nullable=True),
        sa.Column("transcripcion_ia", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        # 6.1/6.2/6.3 Diagnóstico, plan, prevención
        sa.Column("diagnosticos", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("plan_manejo", sa.Text(), nullable=True),
        sa.Column("medicamentos", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("estudios_solicitados", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("prevencion", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("proxima_cita_dias", sa.Integer(), nullable=True),
        # TimestampMixin
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.ForeignKeyConstraint(["id_consulta"], ["consultas.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("id_consulta", name="uq_gineco_consulta"),
    )
    op.create_index("idx_gineco_consulta", "consultas_ginecologia_obstetricia", ["id_consulta"])

    # ── 4. Trigger updated_at para la nueva tabla ───────────
    op.execute("""
        CREATE TRIGGER trigger_updated_at_consultas_ginecologia_obstetricia
        BEFORE UPDATE ON consultas_ginecologia_obstetricia
        FOR EACH ROW EXECUTE PROCEDURE update_updated_at_column();
    """)

    # ════════════════════════════════════════════════════════
    # PORCIÓN FASE 4.2 — Subsistema de Adjuntos de Consulta
    # ════════════════════════════════════════════════════════

    # ── 5. ENUM categoria_adjunto_enum ──────────────────────
    # (se crea vía sa.Enum() en la columna de la tabla abajo)

    # ── 6. Tabla adjuntos_consulta ──────────────────────────
    op.create_table(
        "adjuntos_consulta",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("id_consulta", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("id_medico", postgresql.UUID(as_uuid=True), nullable=False),
        # Identificación del archivo
        sa.Column("nombre_original", sa.String(255), nullable=False),
        sa.Column("mime_type", sa.String(100), nullable=False),
        sa.Column(
            "categoria",
            sa.Enum(
                "imagenologia", "fotografia_clinica", "colposcopia",
                "ecografia", "radiografia", "documento",
                "firma_consentimiento", "laboratorio", "otro",
                name="categoria_adjunto_enum"
            ),
            nullable=False,
        ),
        sa.Column("descripcion", sa.String(500), nullable=True),
        # Contenido y storage
        sa.Column("archivo_bin", sa.LargeBinary(), nullable=False),
        sa.Column("tamano_bytes", sa.BigInteger(), nullable=False),
        sa.Column("checksum_sha256", sa.String(64), nullable=False),
        # Metadatos clínicos
        sa.Column("metadatos_clinicos", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        # Soft delete
        sa.Column("activo", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        # TimestampMixin
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.ForeignKeyConstraint(["id_consulta"], ["consultas.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["id_medico"], ["usuarios.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_adj_consulta", "adjuntos_consulta", ["id_consulta"])
    op.create_index("idx_adj_medico", "adjuntos_consulta", ["id_medico"])

    # ── 7. Trigger updated_at para adjuntos_consulta ───────
    op.execute("""
        CREATE TRIGGER trigger_updated_at_adjuntos_consulta
        BEFORE UPDATE ON adjuntos_consulta
        FOR EACH ROW EXECUTE PROCEDURE update_updated_at_column();
    """)


def downgrade() -> None:
    # ── Porción Fase 4.2 — Adjuntos (destructor en orden inverso) ──
    op.execute(
        "DROP TRIGGER IF EXISTS trigger_updated_at_adjuntos_consulta "
        "ON adjuntos_consulta"
    )
    op.drop_index("idx_adj_medico", table_name="adjuntos_consulta")
    op.drop_index("idx_adj_consulta", table_name="adjuntos_consulta")
    op.drop_table("adjuntos_consulta")
    op.execute("DROP TYPE IF EXISTS categoria_adjunto_enum")

    # ── Porción Fase 4.1 — Ginecología y Obstetricia ──
    # ── 4. Eliminar trigger (DROP TRIGGER IF EXISTS, no falla si no existe) ──
    op.execute(
        "DROP TRIGGER IF EXISTS trigger_updated_at_consultas_ginecologia_obstetricia "
        "ON consultas_ginecologia_obstetricia"
    )

    # ── 3. Eliminar tabla ───────────────────────────────────
    op.drop_index("idx_gineco_consulta", table_name="consultas_ginecologia_obstetricia")
    op.drop_table("consultas_ginecologia_obstetricia")

    # ── 2. Eliminar nuevos ENUMs (los creados en esta migración) ──
    for enum in ("figo_miometrial_enum", "orads_mr_enum", "anticonceptivo_enum", "abordaje_quirurgico_gineco_enum"):
        op.execute(f"DROP TYPE IF EXISTS {enum}")

    # ── 1. Valores añadidos a ENUMs existentes ──────────────
    # PostgreSQL NO permite eliminar valores individuales de un ENUM.
    # La única forma es recrear el ENUM (lo que rompería las filas existentes
    # en consultas.especialidad, usuarios.rol y audit_logs.recurso/accion).
    # Se deja documentado: el downgrade es NO destructivo y los valores
    # añadidos permanecen como superset inofensivo.
    # Para una reversión completa habría que recrear los ENUMs con la
    # lista reducida y migrar las filas — fuera del alcance de este downgrade.
