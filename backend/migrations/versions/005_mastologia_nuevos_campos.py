"""Migracion 005 — Campos adicionales para Mastologia (enfermedad_actual, eco_mamario, mamografia, nota_adicional_birads)"""

from typing import Sequence, Union
import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision = "005_mastologia_nuevos_campos"
down_revision = "004_cirugia_nuevos_campos"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "consultas_mastologia",
        sa.Column("enfermedad_actual", sa.Text(), nullable=True, comment="Evolución de la enfermedad actual"),
    )
    op.add_column(
        "consultas_mastologia",
        sa.Column("eco_mamario", sa.Text(), nullable=True, comment="Hallazgos observados en eco mamario"),
    )
    op.add_column(
        "consultas_mastologia",
        sa.Column("mamografia", sa.Text(), nullable=True, comment="Hallazgos observados en mamografía"),
    )
    op.add_column(
        "consultas_mastologia",
        sa.Column("nota_adicional_birads", sa.Text(), nullable=True, comment="Nota adicional de la evaluación BI-RADS"),
    )


def downgrade() -> None:
    op.drop_column("consultas_mastologia", "nota_adicional_birads")
    op.drop_column("consultas_mastologia", "mamografia")
    op.drop_column("consultas_mastologia", "eco_mamario")
    op.drop_column("consultas_mastologia", "enfermedad_actual")
