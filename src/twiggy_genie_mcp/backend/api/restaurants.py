from fastapi import APIRouter,Depends,HTTPException,Query
from sqlalchemy import func,select
from sqlalchemy.orm import Session,selectinload

from ..db.session import get_db
from ..models import Restaurant,Dish
from ..models.user import User
from ..core.security import get_current_user
from ..services.eta import eta_minutes,normalize_city
from ..schemas.restaurant import (
    RestaurantResponse,
    RestaurantSearchResponse,
    RestaurantMenuResponse
)

router=APIRouter()

@router.get("/restaurants",response_model=list[RestaurantSearchResponse])
def search_restaurants(
    city: str | None= None,
    cuisine: str | None= None,
    min_rating: float | None= Query(None,ge=0,le=5),
    max_price: float | None= Query(None,gt=0),
    veg_only: bool= False,
    jain_only: bool= False,
    max_spice: int | None= Query(None,ge=0,le=5),
    max_eta: int | None= Query(None,gt=0),
    q: str | None = None,
    include_closed: bool= False,
    db: Session= Depends(get_db),
    user: User=Depends(get_current_user)
):
    try:
        search_city=normalize_city(city) if city else user.city
    except ValueError as error:
        raise HTTPException(400,str(error))

    conditions=[Restaurant.city==search_city]

    #restaurant level filters
    if cuisine:
        conditions.append(Restaurant.cuisine.ilike(f"%{cuisine}%"))

    if min_rating is not None:
        conditions.append(Restaurant.rating>=min_rating)

    if q:
        conditions.append(Restaurant.name.ilike(f"%{q}%"))

    if not include_closed:
        conditions.append(Restaurant.is_open.is_(True))

    #dish level filters
    if veg_only or user.diet in ("veg","jain"):
        conditions.append(Dish.veg_type=="veg")

    if jain_only or user.diet=="jain":
        conditions.append(Dish.veg_type=="veg")
        conditions.append(Dish.jain_friendly.is_(True))

    if max_price is not None:
        conditions.append(Dish.price<=max_price)

    if max_spice is not None:
        conditions.append(Dish.spice_level<=max_spice)

    #one row per restaurant, with its fastest matching dish
    stmt=(
        select(Restaurant,func.min(Dish.prep_minutes))
        .join(Dish,Dish.restaurant_id==Restaurant.id)
        .where(*conditions)
        .group_by(Restaurant.id)
        .order_by(Restaurant.rating.desc(),Restaurant.id)
    )

    results=[]

    for restaurant,fastest_prep in db.execute(stmt):
        eta=eta_minutes(fastest_prep,restaurant,user)

        if max_eta is not None and eta>max_eta:
            continue

        results.append({
            **RestaurantResponse.model_validate(restaurant).model_dump(),
            "eta_minutes":eta,
        })

    return results

@router.get("/restaurants/{restaurant_id}/menu",
            response_model=RestaurantMenuResponse
            )
def get_menu(
    restaurant_id: str,
    db:Session=Depends(get_db),
    user: User=Depends(get_current_user)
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

    for dish in restaurant.dishes:
        dish.eta_minutes=eta_minutes(dish.prep_minutes,restaurant,user)

    return restaurant
