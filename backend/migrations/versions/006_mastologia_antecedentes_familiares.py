"""Migracion 006 — Antecedentes familiares estructurados en Mastología
Reemplaza el campo de texto libre antecedentes_familiares_cancer
por tres campos clínicos precisos:
  - cancer_mama_familiar (bool)
  - parentesco_edad_cancer_mama (text)
  - cancer_ovario_pancreas_prostata_familiar (bool)
Elimina el campo diagnosticos (JSONB) — se gestiona en plan de manejo.
"""

from typing import Sequence, Union
import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision = "006_mastologia_ant_fam"
down_revision = "005_mastologia_nuevos_campos"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Agregar nuevos campos de antecedentes familiares
    op.add_column(
        "consultas_mastologia",
        sa.Column("cancer_mama_familiar", sa.Boolean(), nullable=True,
                  comment="Cáncer de mama en familiares de 1.º y 2.º grado"),
    )
    op.add_column(
        "consultas_mastologia",
        sa.Column("parentesco_edad_cancer_mama", sa.Text(), nullable=True,
                  comment="Parentesco y edad al diagnóstico"),
    )
    op.add_column(
        "consultas_mastologia",
        sa.Column("cancer_ovario_pancreas_prostata_familiar", sa.Boolean(), nullable=True,
                  comment="Cáncer de ovario, páncreas o próstata en la familia"),
    )

    # Eliminar columnas obsoletas
    op.drop_column("consultas_mastologia", "antecedentes_familiares_cancer")
    op.drop_column("consultas_mastologia", "diagnosticos")


def downgrade() -> None:
    # Restaurar columnas originales
    op.add_column(
        "consultas_mastologia",
        sa.Column("antecedentes_familiares_cancer", sa.Text(), nullable=True),
    )
    op.add_column(
        "consultas_mastologia",
        sa.Column("diagnosticos", sa.dialects.postgresql.JSONB(), nullable=True),
    )

    # Eliminar los nuevos campos
    op.drop_column("consultas_mastologia", "cancer_ovario_pancreas_prostata_familiar")
    op.drop_column("consultas_mastologia", "parentesco_edad_cancer_mama")
    op.drop_column("consultas_mastologia", "cancer_mama_familiar")
