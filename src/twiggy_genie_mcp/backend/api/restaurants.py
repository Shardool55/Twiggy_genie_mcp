from fastapi import APIRouter,Depends,HTTPException,Query
from sqlalchemy import select,exists
from sqlalchemy.orm import Session,selectinload

from ..db.session import get_db
from ..models import Restaurant,Dish
from ..schemas.restaurant import (
    RestaurantResponse,
    RestaurantMenuResponse
)

router=APIRouter()

@router.get("/restaurants",response_model=list[RestaurantResponse]
            )
def search_restaurants(
    city: str | None= None,
    cuisine: str | None= None,
    min_rating: float | None= Query(None,ge=0,le=5),
    max_price: float | None= Query(None,gt=0),
    veg_only: bool= False,
    jain_only: bool= False,
    max_spice: int | None= Query(None,ge=1,le=5),
    q: str | None = None,
    include_closed: bool= False,
    db: Session= Depends(get_db)
):
    stmt=select(Restaurant)

    if city:
        stmt=stmt.where(
            Restaurant.city.ilike(city)
        )

    if cuisine:
        stmt=stmt.where(
            Restaurant.cuisine.ilike(f"%{cuisine}%")
        )

    if min_rating is not None:
        stmt=stmt.where(
            Restaurant.rating>=min_rating
        )

    if q:
        stmt=stmt.where(
            Restaurant.name.ilike(f"%{q}%")
        )

    if not include_closed:
        stmt=stmt.where(Restaurant.is_open.is_(True))

    #dish level filters
    dish_conditions=[
        Dish.restaurant_id==Restaurant.id
    ]

    if max_price is not None:
        dish_conditions.append(Dish.price<=max_price)

    if jain_only:
        dish_conditions.append(Dish.jain_friendly.is_(True))

    if max_price is not None:
        dish_conditions.append(
            Dish.spice_level<=max_spice
        )

    if any([
        max_price is not None,
        veg_only,
        jain_only,
        max_spice is not None
    ]):
        stmt=stmt.where(
            exists(
                select(Dish.id).where(*dish_conditions)
            )
        )

    stmt=stmt.order_by(Restaurant.rating.desc())

    return db.scalars(stmt).all()

@router.get("/restaurants/{restaurant_id}/menu",
            response_model=RestaurantMenuResponse
            )
def get_menu(
    restaurant_id: str,
    db:Session=Depends(get_db)
):
    stmt=(
        select(Restaurant)
        .options(selectinload(Restaurant.dishes))
        .where(Restaurant.id==restaurant_id)
    )

    restaurant=db.scalar(stmt)

    if not restaurant:
        raise HTTPException(
            status_code=404,
            detail="Restaurant not found"
        )
    return restaurant