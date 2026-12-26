"""add chats

Revision ID: c4d8a6f0e213
Revises: b7e2d4a18c60

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'c4d8a6f0e213'
down_revision: Union[str, Sequence[str], None] = 'b7e2d4a18c60'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "chats",
        sa.Column(
            "user_id", sa.String(36),
            sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
        ),
        sa.Column("messages", sa.JSON(), nullable=False),
        sa.Column("pending", sa.JSON(), nullable=True),
    )


def downgrade() -> None:
    op.drop_table("chats")
