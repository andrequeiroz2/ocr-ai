"""add layout contexts list

Revision ID: 002
Revises: 001
Create Date: 2026-03-04

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "002"
down_revision: Union[str, None] = "001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "fund_layouts",
        sa.Column("contexts", postgresql.JSONB(), nullable=False, server_default=sa.text("'[]'::jsonb")),
    )
    # Migra extraction_instructions existentes para o primeiro elemento de contexts
    op.execute("""
        UPDATE fund_layouts
        SET contexts = jsonb_build_array(extraction_instructions)
        WHERE extraction_instructions IS NOT NULL AND extraction_instructions != ''
    """)


def downgrade() -> None:
    op.drop_column("fund_layouts", "contexts")
