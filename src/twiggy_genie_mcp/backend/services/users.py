from secrets import token_urlsafe
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..core.config import settings
from ..core.security import create_access_token,hash_password
from ..models.user import User
from .cart import lock_user
from .errors import ServiceError
from .eta import CITY_CENTRES


def create_user(db:Session,*,email:str,password:str,city:str,**profile)->User:
    email=email.lower()

    if db.scalar(select(User).where(User.email==email)):
        raise ServiceError("EMAIL_TAKEN","Email already registered",status=409)

    lat,lng=CITY_CENTRES[city]

    user=User(
        email=email,
        password_hash=hash_password(password),
        city=city,
        lat=lat,
        lng=lng,
        **profile,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def update_profile(db:Session,user:User,changes:dict)->User:
    lock_user(db,user)
    city=changes.get("city",user.city)

    if city!=user.city:
        if "address" not in changes:
            raise ServiceError(
                "ADDRESS_REQUIRED","Send the new address together with the new city"
            )
        user.lat,user.lng=CITY_CENTRES[city]

    for field,value in changes.items():
        setattr(user,field,value)

    db.commit()
    return user


def create_eval_token(db:Session,*,city:str,**profile)->str:
    """A fresh user for the organisers' tests. Nobody knows its password."""
    user=create_user(
        db,
        name="Eval user",
        email=f"eval-{uuid4()}@eval.invalid",
        password=token_urlsafe(32),
        city=city,
        address=f"City centre, {city}",
        **profile,
    )
    return create_access_token(user.id,settings.eval_token_expire_minutes)
