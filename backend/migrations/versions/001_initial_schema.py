"""Migracion inicial HCE-MedPro — Esquema completo

Revision ID: 001_initial_schema
Revises: 
Create Date: 2026-06-27

Crea todas las tablas del sistema HCE-MedPro:
  - pacientes
  - usuarios
  - refresh_tokens
  - consultas
  - consultas_mastologia
  - consultas_cirugia_general
  - estudios_dicom
  - audit_logs
"""
from typing import Sequence, Union

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from alembic import op

# revision identifiers
revision: str = "001_initial_schema"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ── Extensiones PostgreSQL ────────────────────────────────
    op.execute("CREATE EXTENSION IF NOT EXISTS \"uuid-ossp\"")
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")

    # ══════════════════════════════════════════════════════════
    # TABLA: usuarios
    # ══════════════════════════════════════════════════════════
    op.create_table(
        "usuarios",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("cedula", sa.String(25), nullable=False),
        sa.Column("correo", sa.String(150), nullable=False),
        sa.Column("nombres", sa.String(100), nullable=False),
        sa.Column("apellidos", sa.String(100), nullable=False),
        sa.Column("especialidad", sa.String(150), nullable=True),
        sa.Column("registro_medico", sa.String(50), nullable=True),
        sa.Column("password_hash", sa.String(200), nullable=False),
        sa.Column(
            "rol",
            sa.Enum(
                "ARQUITECTO_SISTEMA", "MEDICO_MASTOLOGIA", "MEDICO_CIRUGIA",
                "ENFERMERIA", "LECTURA",
                name="rol_usuario_enum",
            ),
            nullable=False,
        ),
        sa.Column("activo", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("bloqueado", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("intentos_fallidos", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("bloqueado_hasta", sa.DateTime(timezone=True), nullable=True),
        sa.Column("ultimo_login", sa.DateTime(timezone=True), nullable=True),
        sa.Column("ultimo_cambio_password", sa.DateTime(timezone=True), nullable=True, server_default=sa.text("now()")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("cedula", name="uq_usuarios_cedula"),
        sa.UniqueConstraint("correo", name="uq_usuarios_correo"),
    )
    op.create_index("idx_usr_correo_activo", "usuarios", ["correo", "activo"])
    op.create_index("idx_usr_rol", "usuarios", ["rol"])

    # ══════════════════════════════════════════════════════════
    # TABLA: refresh_tokens
    # ══════════════════════════════════════════════════════════
    op.create_table(
        "refresh_tokens",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("id_usuario", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("token_hash", sa.String(200), nullable=False),
        sa.Column("ip_origen", sa.String(45), nullable=True),
        sa.Column("user_agent", sa.Text(), nullable=True),
        sa.Column("creado_en", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("expira_en", sa.DateTime(timezone=True), nullable=False),
        sa.Column("usado", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("revocado", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.ForeignKeyConstraint(["id_usuario"], ["usuarios.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_rt_usuario_vigente", "refresh_tokens", ["id_usuario", "usado", "revocado"])

    # ══════════════════════════════════════════════════════════
    # TABLA: pacientes
    # ══════════════════════════════════════════════════════════
    op.create_table(
        "pacientes",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("nro_expediente", sa.String(20), nullable=False, comment="Número secuencial: EXP-YYYY-NNNN"),
        sa.Column("cedula_identidad", sa.String(25), nullable=False),
        sa.Column(
            "tipo_documento",
            sa.Enum("CC", "CE", "PA", "RC", "TI", name="tipo_documento_enum"),
            nullable=False,
        ),
        sa.Column("nombres", sa.String(100), nullable=False),
        sa.Column("apellidos", sa.String(100), nullable=False),
        sa.Column("fecha_nacimiento", sa.Date(), nullable=False),
        sa.Column(
            "sexo",
            sa.Enum("F", "M", "Otro", name="sexo_enum"),
            nullable=False,
        ),
        sa.Column("grupo_sanguineo", sa.String(5), nullable=True),
        sa.Column("direccion", sa.String(300), nullable=True),
        sa.Column("ocupacion", sa.String(150), nullable=True),
        sa.Column("telefono", sa.String(25), nullable=False),
        sa.Column("telefono_alt", sa.String(25), nullable=True),
        sa.Column("correo", sa.String(150), nullable=True),
        sa.Column("eps", sa.String(200), nullable=True),
        sa.Column(
            "regimen",
            sa.Enum("Contributivo", "Subsidiado", "Particular", "Otro", name="regimen_enum"),
            nullable=False,
            server_default="Particular",
        ),
        sa.Column("activo", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("observaciones", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("nro_expediente", name="uq_pac_expediente"),
        sa.UniqueConstraint("cedula_identidad", name="uq_pac_cedula"),
    )
    op.create_index("idx_pac_apellidos", "pacientes", ["apellidos"])
    op.create_index("idx_pac_cedula", "pacientes", ["cedula_identidad"])
    op.create_index("idx_pac_expediente", "pacientes", ["nro_expediente"])
    op.create_index("idx_pac_nombre_completo", "pacientes", ["apellidos", "nombres"])

    # ══════════════════════════════════════════════════════════
    # TABLA: consultas (base — todas las especialidades)
    # ══════════════════════════════════════════════════════════
    op.create_table(
        "consultas",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("id_paciente", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("id_medico", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("fecha_consulta", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "especialidad",
            sa.Enum("Mastología", "Cirugía General", name="especialidad_enum"),
            nullable=False,
        ),
        sa.Column(
            "tipo_consulta",
            sa.Enum(
                "Primera Vez", "Control", "Urgencia", "Seguimiento",
                "Preoperatorio", "Postoperatorio",
                name="tipo_consulta_enum",
            ),
            nullable=False,
            server_default="Primera Vez",
        ),
        sa.Column("motivo_consulta", sa.Text(), nullable=False),
        sa.Column("informe_generado", sa.Text(), nullable=True),
        sa.Column("informe_firmado", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("activa", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.ForeignKeyConstraint(["id_paciente"], ["pacientes.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["id_medico"], ["usuarios.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_cons_paciente", "consultas", ["id_paciente"])
    op.create_index("idx_cons_fecha", "consultas", ["fecha_consulta"])

    # ══════════════════════════════════════════════════════════
    # TABLA: consultas_mastologia
    # ══════════════════════════════════════════════════════════
    op.create_table(
        "consultas_mastologia",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("id_consulta", postgresql.UUID(as_uuid=True), nullable=False),
        # Gineco-obstétrico
        sa.Column("menarquia", sa.Integer(), nullable=True),
        sa.Column("gesta", sa.Integer(), nullable=True, server_default=sa.text("0")),
        sa.Column("para", sa.Integer(), nullable=True, server_default=sa.text("0")),
        sa.Column("abortos", sa.Integer(), nullable=True, server_default=sa.text("0")),
        sa.Column("cesareas", sa.Integer(), nullable=True, server_default=sa.text("0")),
        sa.Column("menopausia", sa.Boolean(), nullable=True),
        sa.Column("edad_menopausia", sa.Integer(), nullable=True),
        sa.Column("lactancia", sa.Boolean(), nullable=True),
        sa.Column("meses_lactancia", sa.Integer(), nullable=True),
        sa.Column("uso_anticonceptivos", sa.Boolean(), nullable=True),
        sa.Column("tipo_anticonceptivo", sa.String(200), nullable=True),
        sa.Column("terapia_hormonal", sa.Boolean(), nullable=True),
        # Antecedentes
        sa.Column("antecedentes_familiares_cancer", sa.Text(), nullable=True),
        # Mastograma interactivo (JSON completo)
        sa.Column("mastograma_data", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        # BI-RADS
        sa.Column(
            "birads_derecha",
            sa.Enum("0", "1", "2", "3", "4A", "4B", "4C", "5", "6", name="birads_enum"),
            nullable=True,
        ),
        sa.Column(
            "birads_izquierda",
            sa.Enum("0", "1", "2", "3", "4A", "4B", "4C", "5", "6", name="birads_enum"),
            nullable=True,
        ),
        sa.Column("justificacion_birads", sa.Text(), nullable=True),
        # TNM
        sa.Column("tnm_t", sa.String(10), nullable=True),
        sa.Column("tnm_n", sa.String(10), nullable=True),
        sa.Column("tnm_m", sa.String(5), nullable=True),
        sa.Column("estadio_clinico", sa.String(50), nullable=True),
        # IHQ + Diagnósticos + Plan
        sa.Column("inmunohistoquimica", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("diagnosticos", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("plan_manejo", sa.Text(), nullable=True),
        sa.Column("proxima_cita_dias", sa.Integer(), nullable=True),
        sa.Column("medicamentos", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("estudios_solicitados", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.ForeignKeyConstraint(["id_consulta"], ["consultas.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("id_consulta", name="uq_mast_consulta"),
    )

    # ══════════════════════════════════════════════════════════
    # TABLA: consultas_cirugia_general
    # ══════════════════════════════════════════════════════════
    op.create_table(
        "consultas_cirugia_general",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("id_consulta", postgresql.UUID(as_uuid=True), nullable=False),
        # Signos vitales
        sa.Column("presion_arterial", sa.String(20), nullable=True),
        sa.Column("frecuencia_cardiaca", sa.Integer(), nullable=True),
        sa.Column("frecuencia_respiratoria", sa.Integer(), nullable=True),
        sa.Column("temperatura", sa.Float(), nullable=True),
        sa.Column("saturacion_o2", sa.Float(), nullable=True),
        sa.Column("peso_kg", sa.Float(), nullable=True),
        sa.Column("talla_cm", sa.Float(), nullable=True),
        # Escala ASA
        sa.Column(
            "asa",
            sa.Enum("ASA I", "ASA II", "ASA III", "ASA IV", "ASA V", "ASA VI", name="asa_enum"),
            nullable=True,
        ),
        sa.Column("justificacion_asa", sa.Text(), nullable=True),
        # Charlson
        sa.Column("charlson_score", sa.Integer(), nullable=True),
        sa.Column("charlson_comorbilidades", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("charlson_mortalidad_10a", sa.String(20), nullable=True),
        # Examen abdominal (JSON)
        sa.Column("examen_abdominal", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        # Procedimiento
        sa.Column("procedimiento_planeado", sa.Text(), nullable=True),
        sa.Column("consentimiento_firmado", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("tecnica_anestesia", sa.String(50), nullable=True),
        sa.Column("tiempo_quirurgico_min", sa.Integer(), nullable=True),
        # Plan
        sa.Column("diagnosticos", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("plan_manejo", sa.Text(), nullable=True),
        sa.Column("medicamentos", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("proxima_cita_dias", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.ForeignKeyConstraint(["id_consulta"], ["consultas.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("id_consulta", name="uq_cir_consulta"),
    )

    # ══════════════════════════════════════════════════════════
    # TABLA: estudios_dicom
    # ══════════════════════════════════════════════════════════
    op.create_table(
        "estudios_dicom",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("id_consulta", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("orthanc_study_id", sa.String(100), nullable=False),
        sa.Column("study_instance_uid", sa.String(200), nullable=True),
        sa.Column("modalidad", sa.String(10), nullable=True, comment="MG, US, MR, CT, CR"),
        sa.Column("descripcion_estudio", sa.String(300), nullable=True),
        sa.Column("fecha_estudio", sa.DateTime(timezone=True), nullable=True),
        sa.Column("notas", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.ForeignKeyConstraint(["id_consulta"], ["consultas.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_dicom_consulta", "estudios_dicom", ["id_consulta"])
    op.create_index("idx_dicom_orthanc_id", "estudios_dicom", ["orthanc_study_id"])

    # ══════════════════════════════════════════════════════════
    # TABLA: audit_logs
    # ══════════════════════════════════════════════════════════
    op.create_table(
        "audit_logs",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("id_usuario", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("nombre_usuario", sa.String(200), nullable=True),
        sa.Column("rol_usuario", sa.String(50), nullable=True),
        sa.Column(
            "accion",
            sa.Enum(
                "LOGIN_OK", "LOGIN_FALLIDO", "LOGOUT", "TOKEN_RENOVADO", "CUENTA_BLOQUEADA",
                "PACIENTE_CREADO", "PACIENTE_CONSULTADO", "PACIENTE_ACTUALIZADO", "PACIENTE_DESACTIVADO",
                "CONSULTA_CREADA", "CONSULTA_ACTUALIZADA", "CONSULTA_FIRMADA",
                "DICOM_CONSULTADO", "DICOM_ASOCIADO",
                "INFORME_GENERADO", "INFORME_DESCARGADO",
                "USUARIO_CREADO", "USUARIO_MODIFICADO", "USUARIO_DESBLOQUEADO", "USUARIO_DESACTIVADO",
                name="accion_audit_enum",
            ),
            nullable=False,
        ),
        sa.Column(
            "recurso",
            sa.Enum(
                "sistema", "paciente", "consulta",
                "mastologia", "cirugia_general",
                "dicom", "informe", "usuario", "audit_log",
                name="recurso_audit_enum",
            ),
            nullable=False,
        ),
        sa.Column("id_recurso", sa.String(100), nullable=True),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("ip_address", sa.String(45), nullable=True),
        sa.Column("user_agent", sa.String(300), nullable=True),
        sa.Column("exitoso", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("mensaje_error", sa.Text(), nullable=True),
        sa.Column("metadatos", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.ForeignKeyConstraint(["id_usuario"], ["usuarios.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_audit_usuario_tiempo", "audit_logs", ["id_usuario", "timestamp"])
    op.create_index("idx_audit_recurso_id", "audit_logs", ["recurso", "id_recurso"])
    op.create_index("idx_audit_accion_tiempo", "audit_logs", ["accion", "timestamp"])

    # ── Trigger para updated_at automático ────────────────────
    op.execute("""
        CREATE OR REPLACE FUNCTION update_updated_at_column()
        RETURNS TRIGGER AS $$
        BEGIN
            NEW.updated_at = now();
            RETURN NEW;
        END;
        $$ language 'plpgsql';
    """)

    for tabla in ["usuarios", "pacientes", "consultas", "consultas_mastologia",
                  "consultas_cirugia_general", "estudios_dicom"]:
        op.execute(f"""
            CREATE TRIGGER trigger_updated_at_{tabla}
            BEFORE UPDATE ON {tabla}
            FOR EACH ROW EXECUTE PROCEDURE update_updated_at_column();
        """)

    # ── Usuario administrador inicial ─────────────────────────
    # NOTA: Cambiar la contraseña inmediatamente en producción.
    # Password por defecto: Admin@HCE2024! (hash bcrypt factor 12)
    op.execute("""
        INSERT INTO usuarios (
            id, cedula, correo, nombres, apellidos,
            rol, password_hash, activo,
            especialidad, registro_medico
        ) VALUES (
            uuid_generate_v4(),
            'ADMIN001',
            'admin@hce-medpro.local',
            'Administrador',
            'Sistema',
            'ARQUITECTO_SISTEMA',
            '$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36WQoeG6Lruj3vjPGga31lW',
            true,
            'Administración de Sistemas',
            'ADMIN-001'
        )
        ON CONFLICT (correo) DO NOTHING;
    """)
    # La contraseña inicial es: Admin@HCE2024!
    # OBLIGATORIO: cambiarla en el primer login con POST /api/v1/auth/cambiar-contrasena


def downgrade() -> None:
    # Eliminar en orden inverso (respetando FK)
    op.drop_table("audit_logs")
    op.drop_table("estudios_dicom")
    op.drop_table("consultas_cirugia_general")
    op.drop_table("consultas_mastologia")
    op.drop_table("consultas")
    op.drop_table("pacientes")
    op.drop_table("refresh_tokens")
    op.drop_table("usuarios")

    # Eliminar enums
    for enum in [
        "rol_usuario_enum", "tipo_documento_enum", "sexo_enum",
        "regimen_enum", "especialidad_enum", "tipo_consulta_enum",
        "birads_enum", "asa_enum", "accion_audit_enum", "recurso_audit_enum",
    ]:
        op.execute(f"DROP TYPE IF EXISTS {enum}")

    # Eliminar trigger function
    op.execute("DROP FUNCTION IF EXISTS update_updated_at_column")
