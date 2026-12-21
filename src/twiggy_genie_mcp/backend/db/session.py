from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from ..core.config import settings

DATABASE_URL=settings.database_url

#using psycopg 3 driver
if DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL=DATABASE_URL.replace(
        "postgresql://",
        "postgresql+psycopg://",
        1
    )


engine=create_engine(
    DATABASE_URL,
    pool_pre_ping= True
)

SessionLocal=sessionmaker(
    bind= engine,
    autoflush= False,
    expire_on_commit= False
)

def get_db():
    db=SessionLocal()
    try:
        yield db
    finally:
        db.close()