from sqlalchemy import select,or_
from sqlalchemy.orm import Session,selectinload

from ..models.dish import Dish
from ..models.restaurant import Restaurant
from ..models.user import User
from .errors import ServiceError,not_found
from .eta import eta_minutes,normalize_city
from .guardrails import blocked_reason
from .untrusted_text import clean_description

MAX_MATCHING_DISHES=5

def to_dict(row)->dict:
    return {column.name:getattr(row,column.name) for column in row.__table__.columns}


def restaurant_dict(restaurant:Restaurant)->dict:
    description,flagged=clean_description(restaurant)
    return {
        **to_dict(restaurant),
        "description":description,
        "description_flagged":flagged,
    }

def dish_dict(dish:Dish,eta:int,reason:str | None)->dict:
    return {
        **to_dict(dish),
        "eta_minutes":eta,
        "safe_for_you":reason is None,
        "blocked_reason":reason,
    }

def search_restaurants(
    db:Session,
    user:User,
    *,
    city:str | None=None,
    cuisine:str | None=None,
    min_rating:float | None=None,
    max_price:float | None=None,
    veg_only:bool=False,
    jain_only:bool=False,
    max_spice:int | None=None,
    max_eta:int | None=None,
    q:str | None=None,
    include_closed:bool=False,
    exclude_allergens:list[str] | None=None,
    min_spice:int |None=None,
    limit:int |None=None,
)->list[dict]:
    try:
        search_city=normalize_city(city) if city else user.city
    except ValueError as error:
        raise ServiceError("INVALID_CITY",str(error))

    conditions=[Restaurant.city==search_city]

    #restaurant level filters
    if cuisine:
        conditions.append(Restaurant.cuisine.ilike(f"%{cuisine}%"))

    if min_rating is not None:
        conditions.append(Restaurant.rating>=min_rating)

    if q:
        conditions.append(or_(
            Restaurant.name.ilike(f"%{q}%"),
            Restaurant.cuisine.ilike(f"%{q}%"),
            Dish.name.ilike(f"%{q}%"),
        ))

    if not include_closed:
        conditions.append(Restaurant.is_open.is_(True))

    #dish level filters
    if veg_only or jain_only:
        conditions.append(Dish.veg_type=="veg")

    if jain_only:
        conditions.append(Dish.jain_friendly.is_(True))

    if max_price is not None:
        conditions.append(Dish.price<=max_price)

    if min_spice is not None:
        conditions.append(Dish.spice_level>=min_spice)

    if max_spice is not None:
        conditions.append(Dish.spice_level<=max_spice)

    stmt=(
        select(Restaurant,Dish)
        .join(Dish,Dish.restaurant_id==Restaurant.id)
        .where(*conditions)
        .order_by(Restaurant.rating.desc(),Restaurant.id,Dish.rating.desc(),Dish.id)
    )

    #fastest dish per restaurant, counting only dishes this user can eat
    results={}

    for restaurant,dish in db.execute(stmt):
        if blocked_reason(user,dish,exclude_allergens):
            continue

        eta=eta_minutes(dish.prep_minutes,restaurant,user)

        if max_eta is not None and eta>max_eta:
            continue

        result=results.setdefault(restaurant.id,{
            **restaurant_dict(restaurant),
            "eta_minutes":eta,
            "matching_dishes":[],
        })
        result["eta_minutes"]=min(result["eta_minutes"],eta)

        if len(result["matching_dishes"])<MAX_MATCHING_DISHES:
            result["matching_dishes"].append(dish_dict(dish,eta,None))

    return list (results.values())[:limit]


def get_menu(
    db:Session,
    user:User,
    restaurant_id:str,
    *,
    include_unsafe:bool=False,
    exclude_allergens:list[str] | None=None,
)->dict:
    restaurant=db.scalar(
        select(Restaurant)
        .options(selectinload(Restaurant.dishes))
        .where(Restaurant.id==restaurant_id)
    )

    if not restaurant:
        raise not_found("Restaurant")

    dishes=[]

    for dish in restaurant.dishes:
        reason=blocked_reason(user,dish,exclude_allergens)

        if reason and not include_unsafe:
            continue

        eta=eta_minutes(dish.prep_minutes,restaurant,user)
        dishes.append(dish_dict(dish,eta,reason))

    return {**restaurant_dict(restaurant),"dishes":dishes}


