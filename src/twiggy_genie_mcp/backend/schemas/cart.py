from decimal import Decimal
from pydantic import BaseModel,Field,ConfigDict

class AddCartItem(BaseModel):
    dish_id:str
    quantity:int = Field(default=1,ge=1,le=20)
    replace_cart:bool=False
    exclude_allergens:list[str]=[]

class UpdateCartItem(BaseModel):
    quantity: int =Field(ge=1,le=20)

class CartItemResponse(BaseModel):
    id: str
    dish_id: str
    quantity: int
    unit_price: Decimal
    dish_name: str

    model_config=ConfigDict(from_attributes=True)

class CartResponse(BaseModel):
    id:str
    restaurant_id: str
    items: list[CartItemResponse]
    total: Decimal
