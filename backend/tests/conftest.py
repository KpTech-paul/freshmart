import os
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.main import app
from app.database import Base, get_db
from app import models

@pytest.fixture()
def client(monkeypatch):
    monkeypatch.setenv("FRESHMART_SKIP_STARTUP", "1")
    url = os.getenv("TEST_DATABASE_URL", "sqlite://")
    kwargs = {"connect_args": {"check_same_thread": False}, "poolclass": StaticPool} if url.startswith("sqlite") else {}
    engine = create_engine(url, **kwargs)
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    Base.metadata.create_all(bind=engine)

    db = TestingSession()
    try:
        db.add_all([
            models.Branch(name="FreshMart Kimironko", location="Kimironko, Kigali"),
            models.Branch(name="FreshMart Remera", location="Remera, Kigali"),
            models.Branch(name="FreshMart Nyabugogo", location="Nyabugogo, Kigali"),
        ])
        db.flush()
        db.add_all([
            models.Product(sku="FM-RICE-001", name="Rice 5kg", category="Groceries", price=8500, stock=45, branch_id=1),
            models.Product(sku="FM-MILK-001", name="Fresh milk 1L", category="Dairy", price=1200, stock=80, branch_id=1),
            models.Product(sku="FM-OIL-001", name="Cooking oil 1L", category="Groceries", price=3500, stock=32, branch_id=2),
            models.Product(sku="FM-BREAD-001", name="White bread", category="Bakery", price=900, stock=55, branch_id=3),
        ])
        db.commit()
    finally:
        db.close()

    def override_get_db():
        session = TestingSession()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()
