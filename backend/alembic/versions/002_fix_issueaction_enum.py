"""fix issueaction enum case

Revision ID: 002
Revises: 001
Create Date: 2025-04-28

"""
from typing import Sequence, Union

from alembic import op

revision: str = '002'
down_revision: Union[str, None] = '001'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("""
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM pg_enum WHERE enumlabel = 'edited' AND enumtypid = (SELECT oid FROM pg_type WHERE typname = 'issueaction')) THEN
                ALTER TYPE issueaction RENAME TO issueaction_old;
                CREATE TYPE issueaction AS ENUM ('PENDING', 'ACCEPTED', 'IGNORED', 'FALSE_POSITIVE', 'EDITED');
                ALTER TABLE proofread_issues ALTER COLUMN action TYPE issueaction USING action::text::issueaction;
                DROP TYPE issueaction_old;
            END IF;
        END
        $$;
    """)


def downgrade() -> None:
    pass
