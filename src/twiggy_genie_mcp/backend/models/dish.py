from sqlalchemy import String,Integer,Float,Boolean,ForeignKey,JSON,Numeric
from sqlalchemy.orm import Mapped,mapped_column,relationship
from decimal import Decimal

from ..db.base import Base


class Dish(Base):
    __tablename__="dishes"

    id: Mapped[str]=mapped_column(
        String(10),primary_key=True
    )

    restaurant_id:Mapped[str]=mapped_column(
        ForeignKey("restaurants.id",ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    name: Mapped[str]=mapped_column(
        String(255),nullable=False, index=True
    )

    veg_type: Mapped[str]=mapped_column(
        String(20),nullable=False,index=True
    )

    jain_friendly: Mapped[bool]=mapped_column(
        Boolean,nullable=False,default=False
    )

    spice_level: Mapped[int]=mapped_column(
        Integer,nullable=False
    )

    allergens: Mapped[list[str]]=mapped_column(
        JSON,nullable=False,default=list
    )

    price: Mapped[Decimal]=mapped_column(
        Numeric(10,2),nullable=False,index=True
    )

    prep_minutes: Mapped[int]=mapped_column(
        Integer,nullable=False
    )

    rating: Mapped[float]=mapped_column(
        Float,nullable=False
    )

    restaurant: Mapped["Restaurant"]=relationship(
        back_populates="dishes"
    )