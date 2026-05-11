"""add edited_text field and edited action - already in 000

Revision ID: 001
Revises: 000
Create Date: 2025-04-08

"""
from typing import Sequence, Union

from alembic import op


revision: str = '001'
down_revision: Union[str, None] = '000'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
