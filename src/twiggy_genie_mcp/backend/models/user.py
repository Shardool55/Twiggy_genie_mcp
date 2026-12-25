from uuid import uuid4
from decimal import Decimal

from sqlalchemy import(
    String,Numeric,JSON,DateTime,Float,func
)

from sqlalchemy.orm import Mapped,mapped_column

from ..db.base import Base

class User(Base):
    __tablename__="users"

    id: Mapped[str]=mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid4())
    )

    name: Mapped[str]=mapped_column(
        String(100),
        nullable= False
    )

    email: Mapped[str]=mapped_column(
        String(255),
        unique=True,
        index=True,
        nullable=False
    )

    password_hash: Mapped[str]=mapped_column(
        String(255),
        nullable=False
    )

    city: Mapped[str]=mapped_column(
        String(100),
        nullable=False
    )

    address: Mapped[str]=mapped_column(
        String(500),
        nullable=False
    )

    lat: Mapped[float]=mapped_column(Float,nullable=False)
    lng: Mapped[float]=mapped_column(Float,nullable=False)

    diet: Mapped[str]=mapped_column(
        String(20),
        nullable=False,
        default="nonveg"
    )

    allergens: Mapped[list[str]]=mapped_column(
        JSON,
        nullable=False,
        default=list
    )

    budget: Mapped[Decimal]=mapped_column(
        Numeric(10,2),
        nullable=False,
        default=2000
    )

    created_at: Mapped[DateTime]=mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    