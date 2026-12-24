from uuid import uuid4
from datetime import datetime

from sqlalchemy import(
    String,ForeignKey,DateTime,JSON,func
)

from sqlalchemy.orm import Mapped,mapped_column

from ..db.base import Base

class OrderConfirmation(Base):
    __tablename__="order_confirmations"

    id:Mapped[str]=mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid4())
    )

    user_id: Mapped[str]= mapped_column(
        ForeignKey("users.id",
                   ondelete="CASCADE"),
                   nullable=False
    )

    cart_id: Mapped[str | None] = mapped_column(
        ForeignKey("carts.id",
                   ondelete="SET NULL"),
                   nullable=True
    )

    cart_snapshot: Mapped[dict]= mapped_column(
        JSON,
        nullable=False
    )

    expires_at: Mapped[datetime]= mapped_column(
        DateTime(timezone=True),
        nullable=False
    )

    used_at: Mapped[datetime | None]= mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    created_at: Mapped[datetime]= mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )