import os

os.environ["DATABASE_URL"] = "sqlite://"
os.environ["TESTING"] = "1"
os.environ["TOKEN_SECRET"] = "test-secret-for-tomato-api"
os.environ["PAYMENT_WEBHOOK_SECRET"] = "test-payment-webhook-secret"
os.environ["COOKIE_SECURE"] = "false"

import pytest
from fastapi.testclient import TestClient

from config.db_connect import Base, engine
from main import app


@pytest.fixture
def client():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    with TestClient(app) as test_client:
        yield test_client
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def db_session():
    from config.db_connect import SessionLocal

    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
