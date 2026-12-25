from decimal import Decimal
from typing import Annotated

from pydantic import AfterValidator,BaseModel,ConfigDict,Field

from ..services.eta import normalize_city
from ..services.guardrails import normalize_allergens,normalize_diet

#each type cleans its value, so "bangalore" is saved as "Bengaluru"
Name=Annotated[str,Field(min_length=2,max_length=100)]
Address=Annotated[str,Field(min_length=1,max_length=500)]
City=Annotated[str,AfterValidator(normalize_city)]
Diet=Annotated[str,AfterValidator(normalize_diet)]
Allergens=Annotated[list[str],AfterValidator(normalize_allergens)]
Budget=Annotated[Decimal,Field(gt=0,max_digits=10,decimal_places=2)]


class EvalTokenRequest(BaseModel):
    city:City
    diet:Diet="nonveg"
    allergens:Allergens=[]
    budget:Budget=Decimal("2000")

class EvalTokenResponse(BaseModel):
    token:str

class UserRegister(EvalTokenRequest):
    name:Name
    email:str
    password:str=Field(min_length=8)
    address:Address

class ProfileUpdate(BaseModel):
    #a field that is left out stays as it is
    name:Name | None=None
    address:Address | None=None
    city:City | None=None
    diet:Diet | None=None
    allergens:Allergens | None=None
    budget:Budget | None=None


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
