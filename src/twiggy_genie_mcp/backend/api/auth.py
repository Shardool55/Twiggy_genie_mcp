from fastapi import APIRouter,Depends,HTTPException,status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db.session import get_db
from ..models.user import User
from ..schemas.auth import (
    UserRegister,UserResponse,LoginRequest,TokenResponse
)
from ..core.security import(
    hash_password,verify_password,create_access_token,get_current_user
)

from ..services.eta import CITY_CENTRES

router=APIRouter(prefix="/auth",tags=["Authentication"])

@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def register(
    user_data:UserRegister,
    db:Session=Depends(get_db),
):
    existing_user=db.scalar(
        select(User).where(User.email==user_data.email.lower())
    )

    if existing_user:
        raise HTTPException(
            status_code=409,
            detail="Email already registered"
        )

    lat,lng=CITY_CENTRES[user_data.city]

    user=User(
        name=user_data.name,
        email=user_data.email.lower(),
        password_hash=hash_password(user_data.password),
        city=user_data.city,
        address=user_data.address,
        lat=lat,
        lng=lng,
        diet=user_data.diet,
        allergens=user_data.allergens,
        budget=user_data.budget,
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    return user

@router.post("/login",response_model=TokenResponse)
def login(
    credentials: LoginRequest,
    db: Session= Depends(get_db),
):
    user=db.scalar(
        select(User).where(User.email==credentials.email.lower())
    )

    if not user or not verify_password(
        credentials.password,
        user.password_hash,
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    token=create_access_token(user.id)

    return {
        "access_token":token,
        "token_type": "bearer",
    }

@router.get("/me",response_model=UserResponse)
def get_me(
    current_user: User=Depends(get_current_user),
):
    return current_user