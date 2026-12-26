"""Migracion 007 — Tabla study_snapshots para snapshots DICOM con hash SHA-256

Revision ID: 007_study_snapshots
Revises: 006_mastologia_ant_fam
Create Date: 2026-12-26
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "007_study_snapshots"
down_revision: Union[str, None] = "006_mastologia_ant_fam"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "study_snapshots",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("id_consulta", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("id_estudio_dicom", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("id_medico", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("orthanc_study_id", sa.String(100), nullable=False),
        sa.Column("study_instance_uid", sa.String(200), nullable=True),
        sa.Column("orthanc_series_id", sa.String(100), nullable=True),
        sa.Column("orthanc_instance_id", sa.String(100), nullable=True),
        sa.Column("etiqueta", sa.String(200), nullable=True),
        sa.Column("notas", sa.Text(), nullable=True),
        sa.Column("metadatos_estudio", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("imagen_bin", sa.LargeBinary(), nullable=True),
        sa.Column("mime_type", sa.String(100), nullable=False, server_default="image/png"),
        sa.Column("tamano_bytes", sa.BigInteger(), nullable=False, server_default=sa.text("0")),
        sa.Column("checksum_sha256", sa.String(64), nullable=False, comment="SHA-256 de imagen_bin o metadatos canónicos"),
        sa.Column("activo", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.ForeignKeyConstraint(["id_consulta"], ["consultas.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["id_estudio_dicom"], ["estudios_dicom.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["id_medico"], ["usuarios.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_snap_consulta", "study_snapshots", ["id_consulta"])
    op.create_index("idx_snap_estudio_dicom", "study_snapshots", ["id_estudio_dicom"])
    op.create_index("idx_snap_orthanc_study", "study_snapshots", ["orthanc_study_id"])


def downgrade() -> None:
    op.drop_index("idx_snap_orthanc_study", table_name="study_snapshots")
    op.drop_index("idx_snap_estudio_dicom", table_name="study_snapshots")
    op.drop_index("idx_snap_consulta", table_name="study_snapshots")
    op.drop_table("study_snapshots")
