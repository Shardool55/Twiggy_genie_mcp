from uuid import uuid4
from datetime import datetime

from sqlalchemy import (
    String,Integer,Numeric,ForeignKey,
    DateTime,CheckConstraint,UniqueConstraint,func
)

from sqlalchemy.orm import Mapped,mapped_column,relationship

from ..db.base import Base

class Order(Base):
    __tablename__="orders"

    id: Mapped[str]=mapped_column(
        String(36),
        primary_key=True,
        default=lambda : str(uuid4())
    )

    user_id: Mapped[str]=mapped_column(
        ForeignKey("users.id",
                   ondelete="CASCADE",
                   ),
        nullable=False
    )

    restaurant_id: Mapped[str]=mapped_column(
        ForeignKey("restaurants.id"),
        nullable=False
    )

    status: Mapped[str]= mapped_column(
        String(30),
        default="PLACED",
        nullable=False
    )

    subtotal: Mapped[float]= mapped_column(
        Numeric(10,2),
        nullable=False
    )

    delivery_fee: Mapped[float]=mapped_column(
        Numeric(10,2), 
        nullable=False
    )

    total: Mapped[float]=mapped_column(
        Numeric(10,2),
        nullable=False
    )

    #fixed when the order is placed, the simulator works from these
    prep_minutes: Mapped[int]=mapped_column(Integer,nullable=False)
    eta_minutes: Mapped[int]=mapped_column(Integer,nullable=False)

    delivery_address: Mapped[str]= mapped_column(
        String(500),
        nullable=False
    )

    created_at: Mapped[datetime]=mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    updated_at: Mapped[datetime]= mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now()
    )

    items=relationship(
        "OrderItem",
        back_populates="order",
        cascade="all,delete-orphan"
    )

    events: Mapped[list["OrderEvent"]]=relationship(
        cascade="all,delete-orphan",
        order_by="OrderEvent.id",
    )

    __table_args__=(
        CheckConstraint("subtotal>=0",name="ck_order_subtotal_positive"),
        CheckConstraint("delivery_fee>=0",name="ck_order_delivery_fee_positive"),
        CheckConstraint("total>=0",name="ck_order_total_positive")
    )


class OrderItem(Base):
    __tablename__="order_items"

    id: Mapped[str]= mapped_column(
        String(36),
        primary_key=True,
        default=lambda : str(uuid4())
    )

    order_id: Mapped[str]= mapped_column(
        ForeignKey("orders.id",
                   ondelete="CASCADE"),
                   nullable=False
    )

    dish_id: Mapped[str]=mapped_column(
        ForeignKey("dishes.id"),
        nullable=False
    )

    dish_name: Mapped[str]=mapped_column(
        String(255),
        nullable=False
    )

    quantity: Mapped[int]=mapped_column(
        Integer,
        nullable=False
    )

    unit_price: Mapped[float]=mapped_column(
        Numeric(10,2),
        nullable=False
    )

    order=relationship("Order",
                       back_populates="items")

    dish=relationship("Dish")

    __table_args__=(
        CheckConstraint("quantity>0",name="ck_order_item_quantity_positive"),
        CheckConstraint("unit_price>=0",name="ck_order_item_price_positive"),
    )


class OrderEvent(Base):
    __tablename__="order_events"

    id: Mapped[int]=mapped_column(Integer,primary_key=True)

    order_id: Mapped[str]=mapped_column(
        ForeignKey("orders.id",ondelete="CASCADE"),
        nullable=False
    )

    status: Mapped[str]=mapped_column(String(30),nullable=False)

    at: Mapped[datetime]=mapped_column(
        DateTime(timezone=True),
        nullable=False
    )

    __table_args__=(
        UniqueConstraint("order_id","status",name="uq_order_event_status"),
    )
