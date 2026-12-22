from sqlalchemy import String,Float,Boolean,Integer,JSON
from sqlalchemy.orm import Mapped,mapped_column,relationship

from ..db.base import Base

class Restaurant(Base):
    __tablename__="restaurants"

    id: Mapped[str]=mapped_column(
        String(10),primary_key=True
    )

    cuisine: Mapped[str] = mapped_column(
    String(100),nullable=False,index=True
    )

    name: Mapped[str]=mapped_column(
        String(255),nullable= False, index= True
    )

    city: Mapped[str]=mapped_column(
        String(100), nullable=False, index= True
    )

    description: Mapped[str | None]=mapped_column(
        String,nullable=True
    )

    lat: Mapped[float]=mapped_column(Float,nullable= False)
    lng: Mapped[float]=mapped_column(Float,nullable= False)

    rating: Mapped[float]=mapped_column(
        Float,nullable= False
    )

    open_hours: Mapped[dict]=mapped_column(
        JSON,nullable= False
    )

    is_open: Mapped[bool]= mapped_column(
        Boolean, default=True,nullable=False
    )

    price_band:Mapped[int]=mapped_column(
        Integer,nullable=False
    )

    dishes:Mapped[list["Dish"]]=relationship(
        back_populates="restaurant",
        cascade="all,delete-orphan"
    )