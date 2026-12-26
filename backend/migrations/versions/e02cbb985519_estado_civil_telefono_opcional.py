"""estado_civil_telefono_opcional

Revision ID: e02cbb985519
Revises: 003_voice_transcription
Create Date: 2026-07-12 17:42:06.526443

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'e02cbb985519'
down_revision: Union[str, None] = '003_voice_transcription'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("pacientes", sa.Column("estado_civil", sa.String(30), nullable=True, comment="Soltero/a, Casado/a, Divorciado/a, Viudo/a, Unión Libre"))
    op.alter_column("pacientes", "telefono", nullable=True, type_=sa.String(25))


def downgrade() -> None:
    op.alter_column("pacientes", "telefono", nullable=False, type_=sa.String(25))
    op.drop_column("pacientes", "estado_civil")
