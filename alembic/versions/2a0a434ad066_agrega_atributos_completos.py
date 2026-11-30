"""agrega_atributos_completos

Revision ID: 2a0a434ad066
Revises: 529f2695b38b
Create Date: 2026-10-31 20:11:50.885905

"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

revision: str = "2a0a434ad066"
down_revision: Union[str, Sequence[str], None] = "529f2695b38b"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""

    op.add_column("categorias", sa.Column("descripcion", sa.String(length=200), nullable=True))
    op.add_column("categorias", sa.Column("estado_activo", sa.Boolean(), nullable=True))
    op.add_column("categorias", sa.Column("fecha_creacion", sa.DateTime(), nullable=True))
    op.add_column("clientes", sa.Column("telefono", sa.String(length=20), nullable=True))
    op.add_column("clientes", sa.Column("direccion", sa.String(length=200), nullable=True))


def downgrade() -> None:
    """Downgrade schema."""

    op.drop_column("clientes", "direccion")
    op.drop_column("clientes", "telefono")
    op.drop_column("categorias", "fecha_creacion")
    op.drop_column("categorias", "estado_activo")
    op.drop_column("categorias", "descripcion")
