from datetime import datetime,timedelta,timezone

import jwt
from pwdlib import PasswordHash

from fastapi import Depends,HTTPException,status
from fastapi.security import HTTPBearer,HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from ..core.config import settings
from ..db.session import get_db
from ..models.user import User

password_hash=PasswordHash.recommended()
bearer_scheme=HTTPBearer()

def hash_password(password:str)-> str:
    return password_hash.hash(password)

def verify_password(password:str,hashed_password:str)->bool:
    return password_hash.verify(password,hashed_password)

def create_access_token(user_id:str,expire_minutes:int | None=None)->str:
    expires=datetime.now(timezone.utc)+timedelta(
        minutes=expire_minutes or settings.access_token_expire_minutes
    )

    payload={
        "sub":user_id,
        "exp":expires
    }

    return jwt.encode(
        payload,
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )

# def get_current_user(
#         credentials:HTTPAuthorizationCredentials=Depends(bearer_scheme),
#         db:Session=Depends(get_db),
# )-> User:
#     token=credentials.credentials

#     try:
#         payload=jwt.decode(
#             token,
#             settings.jwt_secret_key,
#             algorithms=[settings.jwt_algorithm],
#         )
#         user_id=payload.get("sub")

#         if not user_id: 
#             raise ValueError("missing user ID")

#     except (jwt.InvalidTokenError,ValueError):
#         raise HTTPException(
#             status_code=status.HTTP_401_UNAUTHORIZED,
#             detail="Invalid or expired token",
#             headers={"WWW-Authenticate":"Bearer"}
#         )

#     user=db.get(User,user_id)

#     if not user:
#         raise HTTPException(
#             status_code=401,
#             detail="User not found",   
#         )

#     return user

def find_token_user(db:Session,token:str)->User | None:
    try:
        payload=jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
        )
    except jwt.InvalidTokenError:
        return None

    return db.get(User,payload.get("sub")or "")

def get_current_user(
        credentials:HTTPAuthorizationCredentials=Depends(bearer_scheme),
        db:Session=Depends(get_db),
)->User:
    user=find_token_user(db,credentials.credentials)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate":"Bearer"}
        )

    return user