"""add user coordinates

Revision ID: a1f3c9d27b54
Revises: c728eb30af52

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'a1f3c9d27b54'
down_revision: Union[str, Sequence[str], None] = 'c728eb30af52'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

CITIES = [
    ("bengaluru", "Bengaluru", 12.9716, 77.5946),
    ("bangalore", "Bengaluru", 12.9716, 77.5946),
    ("mumbai", "Mumbai", 19.0760, 72.8777),
    ("delhi", "Delhi", 28.6139, 77.2090),
    ("hyderabad", "Hyderabad", 17.3850, 78.4867),
    ("chennai", "Chennai", 13.0827, 80.2707),
    ("pune", "Pune", 18.5204, 73.8567),
]


def upgrade() -> None:
    # 1. add as nullable, because existing users have no value yet
    op.add_column("users", sa.Column("lat", sa.Float(), nullable=True))
    op.add_column("users", sa.Column("lng", sa.Float(), nullable=True))

    # 2. fill existing users from their city
    for key, name, lat, lng in CITIES:
        op.execute(
            sa.text(
                "UPDATE users SET city=:name, lat=:lat, lng=:lng "
                "WHERE lower(trim(city))=:key"
            ).bindparams(name=name, lat=lat, lng=lng, key=key)
        )

    # 3. now make them required
    op.alter_column("users", "lat", nullable=False)
    op.alter_column("users", "lng", nullable=False)


def downgrade() -> None:
    op.drop_column("users", "lng")
    op.drop_column("users", "lat")
