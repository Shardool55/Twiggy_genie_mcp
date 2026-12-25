from decimal import Decimal
from typing import Literal

from pydantic import BaseModel,ConfigDict,Field,field_validator

from ..services.eta import normalize_city

class UserRegister(BaseModel):
    name:str=Field(min_length=2,max_length=100)
    email:str
    password:str=Field(min_length=8)
    city:str
    address:str
    diet: Literal["veg","nonveg","jain"]="nonveg"
    allergens:list[str]=[]
    budget: Decimal=Field(default=Decimal("2000"),gt=0)

    @field_validator("city")
    @classmethod
    def check_city(cls,value:str)->str:
        return normalize_city(value)


class UserResponse(BaseModel):
    id:str
    name:str
    email:str
    city:str
    address:str
    diet:str
    allergens: list[str]
    budget:Decimal

    model_config=ConfigDict(from_attributes=True)

class LoginRequest(BaseModel):
    email:str
    password:str

class TokenResponse(BaseModel):
    access_token:str
    token_type:str="bearer"