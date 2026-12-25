from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel,ConfigDict

class OrderItemResponse(BaseModel):
    dish_id:str
    dish_name:str
    quantity:int
    unit_price:Decimal
    subtotal:Decimal

class OrderPreviewResponse(BaseModel):
    confirmation_id:str
    expires_at:datetime
    restaurant_id:str
    items: list[OrderItemResponse]
    subtotal:Decimal
    delivery_fee:Decimal
    total:Decimal
    eta_minutes:int

class OrderResponse(BaseModel):
    id:str
    restaurant_id:str
    status:str
    items: list[OrderItemResponse]
    subtotal:Decimal
    delivery_fee:Decimal
    total:Decimal
    delivery_address:str
    created_At:datetime

class PlaceOrderRequest(BaseModel):
    confirmation_id:str

    model_config=ConfigDict(from_attributes=True)