from fastapi import APIRouter,Depends,Query
from sqlalchemy.orm import Session

from ..db.session import get_db
from ..models.user import User
from ..core.security import get_current_user
from ..services import restaurants as restaurant_service
from ..schemas.restaurant import (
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
    exclude_allergens: list[str]= Query([]),
    db: Session= Depends(get_db),
    user: User=Depends(get_current_user)
):
    return restaurant_service.search_restaurants(
        db,user,
        city=city,
        cuisine=cuisine,
        min_rating=min_rating,
        max_price=max_price,
        veg_only=veg_only,
        jain_only=jain_only,
        max_spice=max_spice,
        max_eta=max_eta,
        q=q,
        include_closed=include_closed,
        exclude_allergens=exclude_allergens,
    )

@router.get("/restaurants/{restaurant_id}/menu",
            response_model=RestaurantMenuResponse
            )
def get_menu(
    restaurant_id: str,
    include_unsafe: bool= False,
    exclude_allergens: list[str]= Query([]),
    db:Session=Depends(get_db),
    user: User=Depends(get_current_user)
):
    return restaurant_service.get_menu(
        db,user,restaurant_id,
        include_unsafe=include_unsafe,
        exclude_allergens=exclude_allergens,
    )
