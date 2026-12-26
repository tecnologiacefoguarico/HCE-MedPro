"""Migracion 003 — Añadir columnas de dictado y auditar acción DICTADO_TRANSCRITO"""

from typing import Sequence, Union

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from alembic import op

# revision identifiers, used by Alembic.
revision = "003_voice_transcription"
down_revision = "002_ginecologia_obstetricia"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ── Añadir nueva acción al enum de auditoría ────────────────────────
    op.execute("ALTER TYPE accion_audit_enum ADD VALUE IF NOT EXISTS 'DICTADO_TRANSCRITO'")

    # ── Mastología: columnas de dictado ────────────────────────────────
    op.add_column(
        "consultas_mastologia",
        sa.Column("notas_dictado", sa.Text(), nullable=True),
    )
    op.add_column(
        "consultas_mastologia",
        sa.Column(
            "transcripcion_ia",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=True,
            comment="Estructura { texto_estructurado, campos_extraidos, modo, timestamp, idioma }",
        ),
    )

    # ── Cirugía General: columnas de dictado ────────────────────────
    op.add_column(
        "consultas_cirugia_general",
        sa.Column("notas_dictado", sa.Text(), nullable=True),
    )
    op.add_column(
        "consultas_cirugia_general",
        sa.Column(
            "transcripcion_ia",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=True,
            comment="Estructura { texto_estructurado, campos_extraidos, modo, timestamp, idioma }",
        ),
    )


def downgrade() -> None:
    # ── Eliminar columnas (el enum permanece, no se puede eliminar valor) ──
    op.drop_column("consultas_cirugia_general", "transcripcion_ia")
    op.drop_column("consultas_cirugia_general", "notas_dictado")
    op.drop_column("consultas_mastologia", "transcripcion_ia")
    op.drop_column("consultas_mastologia", "notas_dictado")
