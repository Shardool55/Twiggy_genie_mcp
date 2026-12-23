from uuid import uuid4

from sqlalchemy import (
    String,ForeignKey,DateTime,func,Index,UniqueConstraint,CheckConstraint
)

from sqlalchemy.orm import Mapped,mapped_column,relationship

from ..db.base import Base

class Cart(Base):
    __tablename__="carts"

    id: Mapped[str]=mapped_column(
        String(36),
        primary_key=True,
        default=lambda:str(uuid4())
    )

    user_id: Mapped[str]=mapped_column(
        ForeignKey("users.id",ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    restaurant_id: Mapped[str]=mapped_column(
        ForeignKey("restaurants.id"),
        nullable=False
    )

    status: Mapped[str]=mapped_column(
        String(20),
        nullable=False,
        default="Active",
    )

    created_at:Mapped[DateTime]=mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    updated_at: Mapped[DateTime]=mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    items: Mapped[list["CartItem"]]=relationship(
        back_populates="cart",
        cascade="all,delete-orphan",
    )

    __table_args__=(
        Index("ix_carts_user_status","user_id","status"),
    )



class CartItem(Base):
    __tablename__="cart_items"

    id:Mapped[str]=mapped_column(
        String(36),
        primary_key=True,
        default=lambda : str(uuid4()),
    )

    cart_id: Mapped[str]=mapped_column(
        ForeignKey("carts.id",ondelete="CASCADE"),
        nullable=False,
    )

    dish_id: Mapped[str]=mapped_column(
        ForeignKey("dishes.id"),
        nullable=False,
    )

    quantity: Mapped[int]=mapped_column(
        nullable=False,
        default=1,
    )

    unit_price: Mapped[float]=mapped_column(
        nullable=False,
    )

    cart: Mapped["Cart"]=relationship(
        back_populates="items",
    )

    dish: Mapped["Dish"] = relationship()

    __table_args__ = (
    UniqueConstraint("cart_id", "dish_id", name="uq_cart_dish"),
    CheckConstraint("quantity > 0", name="ck_cart_item_quantity_positive"),
    )
    