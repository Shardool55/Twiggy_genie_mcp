from pydantic import BaseModel, ConfigDict
from decimal import Decimal

class DishResponse(BaseModel):
    id:str
    restaurant_id: str
    name: str
    veg_type: str
    jain_friendly: bool
    spice_level: int
    allergens: list[str]
    price: Decimal
    prep_minutes: int
    eta_minutes: int
    rating: float

    model_config=ConfigDict(from_attributes=True)

class RestaurantResponse(BaseModel):
    id: str
    name: str
    city: str
    cuisine: str
    description: str | None
    lat: float
    lng: float
    rating: float
    open_hours: object
    is_open: bool
    price_band: int

    model_config=ConfigDict(from_attributes=True)

class RestaurantSearchResponse(RestaurantResponse):
    eta_minutes: int

class RestaurantMenuResponse(RestaurantResponse):
    dishes: list[DishResponse]