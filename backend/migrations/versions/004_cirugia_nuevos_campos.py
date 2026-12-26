"""Migracion 004 — Campos adicionales para Cirugía General (enfermedad_actual, antecedentes, estudios_complementarios, informacion_adicional)"""

from typing import Sequence, Union

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from alembic import op

# revision identifiers, used by Alembic.
revision = "004_cirugia_nuevos_campos"
down_revision = "e02cbb985519"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "consultas_cirugia_general",
        sa.Column("enfermedad_actual", sa.Text(), nullable=True),
    )
    op.add_column(
        "consultas_cirugia_general",
        sa.Column(
            "antecedentes",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=True,
            comment="Antecedentes patológicos, no patológicos y familiares",
        ),
    )
    op.add_column(
        "consultas_cirugia_general",
        sa.Column(
            "estudios_complementarios",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=True,
            comment="Estudios de imagenología, hallazgos y pruebas especiales",
        ),
    )
    op.add_column(
        "consultas_cirugia_general",
        sa.Column("informacion_adicional", sa.Text(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("consultas_cirugia_general", "informacion_adicional")
    op.drop_column("consultas_cirugia_general", "estudios_complementarios")
    op.drop_column("consultas_cirugia_general", "antecedentes")
    op.drop_column("consultas_cirugia_general", "enfermedad_actual")
