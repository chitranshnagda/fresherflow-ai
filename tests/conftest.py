import os

os.environ["FRESHERFLOW_DEMO"] = "1"
os.environ["DEMO_SECRET"] = "test-secret"
os.environ["DATABASE_URL"] = "sqlite://"

from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

from app import main  # noqa: E402
from app.db import session  # noqa: E402

engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
main.engine = engine


def test_session():
    with Session(engine) as db:
        yield db


main.app.dependency_overrides[session] = test_session
