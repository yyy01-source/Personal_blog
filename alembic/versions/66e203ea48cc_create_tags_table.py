
"""create tags table

Revision ID: 66e203ea48cc
Revises: 01d5e5938d80
Create Date: 2026-11-19 10:16:31.936489
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '66e203ea48cc'
down_revision: Union[str, Sequence[str], None] = '01d5e5938d80'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""

    # 创建标签表
    op.create_table(
        'tags',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('name', sa.String(length=50), nullable=False),
        sa.Column(
            'created_at',
            sa.DateTime(timezone=True),
            server_default=sa.text('(CURRENT_TIMESTAMP)'),
            nullable=False,
        ),
        sa.Column(
            'updated_at',
            sa.DateTime(timezone=True),
            server_default=sa.text('(CURRENT_TIMESTAMP)'),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint('id'),
    )

    op.create_index('ix_tags_id', 'tags', ['id'], unique=False)
    op.create_index('ix_tags_name', 'tags', ['name'], unique=True)

    # 创建文章与标签的多对多关联表
    op.create_table(
        'article_tags',
        sa.Column('article_id', sa.Integer(), nullable=False),
        sa.Column('tag_id', sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ['article_id'],
            ['articles.id'],
            ondelete='CASCADE',
        ),
        sa.ForeignKeyConstraint(
            ['tag_id'],
            ['tags.id'],
            ondelete='CASCADE',
        ),
        sa.PrimaryKeyConstraint('article_id', 'tag_id'),
    )


def downgrade() -> None:
    """Downgrade schema."""

    op.drop_table('article_tags')

    op.drop_index('ix_tags_name', table_name='tags')
    op.drop_index('ix_tags_id', table_name='tags')

    op.drop_table('tags')
