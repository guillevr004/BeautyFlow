import secrets
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

import config
import main
from models import engine, Base, initialize, Booking, Client, Service, Payment
from protection import protect
from seed import seed

ORIGIN = "https://salon.netlify.app"

@pytest.fixture
def demo(monkeypatch):
    assert config.mode == "test" and engine.dialect.name == "sqlite"
    monkeypatch.setattr(main, "public", True)
    key = secrets.token_urlsafe(32)
    app = FastAPI(openapi_url=None)
    protect(app, [ORIGIN], key)
    app.mount("/", main.app)
    initialize()
    with TestClient(app) as client:
        yield client, {"Origin": ORIGIN, "Authorization":"Bearer "+key}

def test_public(demo):
    client, headers = demo
    path = "/api/clientes"
    assert client.get("/health").json() == {"status":"ok"}
    assert client.get(path, headers={"Origin":"https://otra.example"}).status_code == 403
    cors = client.options(path, headers={"Origin":ORIGIN,"Access-Control-Request-Method":"POST",
        "Access-Control-Request-Headers":"authorization, content-type"})
    assert cors.headers["access-control-allow-origin"] == ORIGIN
    data = {"nombre":"Prueba Demo","telefono":"0000000000"}
    assert client.post(path, json=data).status_code == 403
    assert client.post(path, headers={"Authorization":"Bearer incorrecta"},json=data).status_code == 403
    assert client.put(path+"/1", json=data).status_code == 403
    assert client.delete(path+"/1").status_code == 403
    assert client.post(path, headers=headers, json=dict(data, telefono="1111111")).status_code == 422
    assert client.post(path, headers=headers, json=dict(data, nombre="A"*9000)).status_code == 413
    with engine.connect() as conn:
        conn.exec_driver_sql("BEGIN")
        def override():
            with Session(conn, join_transaction_mode="create_savepoint") as db:
                yield db
        main.app.dependency_overrides[main.session] = override
        try:
            assert client.post(path, headers=headers, json=data).is_success
        finally:
            main.app.dependency_overrides.clear()
            conn.rollback()

def test_limits(demo, monkeypatch):
    monkeypatch.setattr("protection.monotonic", lambda: 60)
    client, _ = demo
    for _ in range(16):
        response = client.post("/api/pagos", json={})
    assert response.status_code == 429

def test_seed_twice():
    isolated = config.database()
    assert isolated.dialect.name == "sqlite"
    Base.metadata.create_all(isolated)
    with Session(isolated) as db:
        db.add(main.Agenda(id=1))
        db.commit()
        def counts():
            return [db.query(m).count() for m in (Client, Service, Booking, Payment)]
        seed(db)
        before = counts()
        seed(db)
        assert all(before) and counts() == before

@pytest.mark.parametrize("origin", ["*", "http://ejemplo.com", ORIGIN+"/ruta", ""])
def test_origins(origin):
    with pytest.raises(RuntimeError):
        config.allowed_origins(origin)

def test_production_refuses_local(monkeypatch):
    monkeypatch.setattr(config,"mode","production")
    monkeypatch.setattr(config,"public",True)
    for k,v in dict(DB_HOST="127.0.0.1", DB_PORT="33081",DB_USER="root",DB_NAME="beautyflow").items():
        monkeypatch.setenv(k,v)
    with pytest.raises(RuntimeError):
        config.database()
