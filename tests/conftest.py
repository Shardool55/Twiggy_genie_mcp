import os
import socket
import threading
import time
from pathlib import Path
from uuid import uuid4

import pytest
import uvicorn

#must run before the app is imported, so tests never use the database from .env
os.environ["DATABASE_URL"]=os.environ.get(
    "TEST_DATABASE_URL",
    "postgresql://postgres:postgres@127.0.0.1:55432/postgres",
)
os.environ["JWT_SECRET_KEY"]="only-for-tests-only-for-tests-only-for-tests"
os.environ["SIM_TIME_SCALE"]="1"

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import func,select,text

from twiggy_genie_mcp.backend.db.seed import seed_database
from twiggy_genie_mcp.backend.db.session import SessionLocal,engine
from twiggy_genie_mcp.backend.main import app
from twiggy_genie_mcp.backend.models import Restaurant

ROOT=Path(__file__).resolve().parents[1]
client=TestClient(app)


class Shopper:
    """A freshly registered user with short helpers for the API."""

    def __init__(self,**profile):
        email=f"{uuid4()}@test.dev"
        body={
            "name":"Test","email":email,"password":"password1",
            "city":"Bengaluru","address":"Home",**profile,
        }
        response=client.post("/api/auth/register",json=body)
        assert response.status_code==201,response.text
        self.profile=response.json()

        login=client.post(
            "/api/auth/login",json={"email":email,"password":"password1"}
        )
        self.headers={"Authorization":f"Bearer {login.json()['access_token']}"}

    def call(self,method,path,**kwargs):
        return client.request(method,"/api"+path,headers=self.headers,**kwargs)

    def add(self,dish_id,quantity=1,**extra):
        body={"dish_id":dish_id,"quantity":quantity,**extra}
        return self.call("POST","/cart/items",json=body)

    def preview(self):
        return self.call("POST","/orders/preview")

    def place(self,confirmation_id,**extra):
        body={"confirmation_id":confirmation_id,**extra}
        return self.call("POST","/orders/place",json=body)

    def order(self,dish_id="D0001"):
        self.add(dish_id)
        return self.place(self.preview().json()["confirmation_id"]).json()


@pytest.fixture(scope="session")
def database():
    assert engine.url.host in ("127.0.0.1","localhost"),"Tests need a local database"

    try:
        with engine.connect() as connection:
            connection.execute(text("select 1"))
    except Exception:
        pytest.exit("Test database is not running. See 'Running the tests' in README.md",1)

    command.upgrade(Config(str(ROOT/"alembic.ini")),"head")

    with SessionLocal() as db:
        if not db.scalar(select(func.count()).select_from(Restaurant)):
            seed_database()


@pytest.fixture(scope="session")
def url(database):
    """Runs the real app on a free port, so we test it like an outside client.
    Shared by all tests, because the MCP session manager can only start once."""
    with socket.socket() as sock:
        sock.bind(("127.0.0.1",0))
        port=sock.getsockname()[1]

    server=uvicorn.Server(uvicorn.Config(app,port=port,log_level="warning"))
    thread=threading.Thread(target=server.run)
    thread.start()
    while not server.started:
        assert thread.is_alive(),"server failed to start"
        time.sleep(0.05)

    yield f"http://127.0.0.1:{port}"
    server.should_exit=True
    thread.join()


@pytest.fixture
def api(database):
    return client


@pytest.fixture
def shopper(database):
    return Shopper


@pytest.fixture
def db(database):
    with SessionLocal() as session:
        yield session


@pytest.fixture
def close_r001(db):
    def set_open(value):
        db.get(Restaurant,"R001").is_open=value
        db.commit()

    yield lambda:set_open(False)
    set_open(True)
