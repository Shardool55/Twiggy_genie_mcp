"""add order timeline

Revision ID: b7e2d4a18c60
Revises: a1f3c9d27b54

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'b7e2d4a18c60'
down_revision: Union[str, Sequence[str], None] = 'a1f3c9d27b54'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("orders", sa.Column("prep_minutes", sa.Integer(), nullable=True))
    op.add_column("orders", sa.Column("eta_minutes", sa.Integer(), nullable=True))

    # old orders: real prep time of their dishes, plus a typical 25 minute trip
    op.execute(
        "UPDATE orders SET prep_minutes=COALESCE(("
        "SELECT max(dishes.prep_minutes) FROM order_items "
        "JOIN dishes ON dishes.id=order_items.dish_id "
        "WHERE order_items.order_id=orders.id), 20)"
    )
    op.execute("UPDATE orders SET eta_minutes=prep_minutes+25")

    op.alter_column("orders", "prep_minutes", nullable=False)
    op.alter_column("orders", "eta_minutes", nullable=False)

    op.create_table(
        "order_events",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "order_id", sa.String(36),
            sa.ForeignKey("orders.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("status", sa.String(30), nullable=False),
        sa.Column("at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("order_id", "status", name="uq_order_event_status"),
    )

    # old orders: record what we know about their history
    op.execute(
        "INSERT INTO order_events (order_id, status, at) "
        "SELECT id, 'PLACED', created_at FROM orders"
    )
    op.execute(
        "INSERT INTO order_events (order_id, status, at) "
        "SELECT id, status, updated_at FROM orders WHERE status<>'PLACED'"
    )


def downgrade() -> None:
    op.drop_table("order_events")
    op.drop_column("orders", "eta_minutes")
    op.drop_column("orders", "prep_minutes")
