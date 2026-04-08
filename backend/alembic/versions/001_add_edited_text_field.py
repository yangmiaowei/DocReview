"""add edited_text field and edited action

Revision ID: 001
Revises: 
Create Date: 2025-04-08

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = '001'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 添加 edited_text 字段
    op.add_column(
        'proofread_issues',
        sa.Column('edited_text', sa.Text(), nullable=True, comment='用户编辑后的文本')
    )
    
    # 更新 action 枚举类型（PostgreSQL）
    # 使用 DO 块来安全地添加枚举值
    op.execute("""
        DO $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_enum WHERE enumlabel = 'edited' AND enumtypid = (SELECT oid FROM pg_type WHERE typname = 'issueaction')) THEN
                ALTER TYPE issueaction ADD VALUE 'edited';
            END IF;
        END
        $$;
    """)


def downgrade() -> None:
    # 删除 edited_text 字段
    op.drop_column('proofread_issues', 'edited_text')
    
    # 注意：PostgreSQL 不支持从枚举类型中删除值
    # 如果需要回滚，需要手动重建枚举类型
