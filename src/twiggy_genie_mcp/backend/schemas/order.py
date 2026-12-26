from datetime import datetime
# from decimal import Decimal

from pydantic import BaseModel,ConfigDict

class OrderItemResponse(BaseModel):
    dish_id:str
    dish_name:str
    quantity:int
    unit_price:float
    subtotal:float

class OrderPreviewResponse(BaseModel):
    confirmation_id:str
    expires_at:datetime
    restaurant_id:str
    restaurant_name:str
    items: list[OrderItemResponse]
    subtotal:float
    delivery_fee:float
    total:float
    eta_minutes:int
    requires_high_value_ack:bool
    budget:float
    over_budget:bool
    over_by:float

class OrderEventResponse(BaseModel):
    status:str
    at:datetime

    model_config=ConfigDict(from_attributes=True)

class OrderResponse(BaseModel):
    id:str
    restaurant_id:str
    status:str
    items: list[OrderItemResponse]
    subtotal:float
    delivery_fee:float
    total:float
    delivery_address:str
    created_at:datetime
    minutes_remaining:int
    history:list[OrderEventResponse]

class PlaceOrderRequest(BaseModel):
    confirmation_id:str
    acknowledge_high_value:bool=False

    model_config=ConfigDict(from_attributes=True)