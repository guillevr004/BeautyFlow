import pytest
from config import mode
if mode != "test":
    raise RuntimeError("Se requiere APP_ENV=test")
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from main import app
from models import engine, session, initialize

@pytest.fixture
def api():
    initialize()
    with engine.connect() as conn:
        conn.exec_driver_sql("BEGIN")
        def override():
            with Session(conn, join_transaction_mode="create_savepoint") as db:
                yield db
        app.dependency_overrides[session] = override
        try:
            yield TestClient(app)
        finally:
            app.dependency_overrides.clear()
            conn.rollback()

def test_flow(api):
    def post(resource, **data):
        result = api.post("/api/"+resource, json=data)
        assert result.status_code == 200, result.text
        return result.json()["id"]
    c = post("clientes", nombre="Prueba ficticia", telefono="0000000")
    s = post("servicios", nombre="Servicio prueba", precio=40000, minutos=45)
    data = dict(cliente=c, servicio=s, estado="pendiente", inicio="2099-05-01T08:00")
    key = post("citas", **data)
    conflict = dict(data, inicio="2099-05-01T08:44")
    assert api.post("/api/citas", json=conflict).status_code == 409
    following = post("citas", **dict(data, inicio="2099-05-01T08:45"))
    assert api.put(f"/api/citas/{following}", json=conflict).status_code == 409
    assert api.put(f"/api/citas/{following}", json=dict(conflict, estado="cancelada")).is_success
    pay = dict(cita=key, metodo="transferencia")
    assert api.post("/api/pagos", json=pay).status_code == 409
    assert api.put(f"/api/citas/{key}", json=dict(data, estado="completada")).is_success
    payment = post("pagos", **pay)
    assert api.post("/api/pagos", json=pay).status_code == 409
    assert api.put(f"/api/citas/{key}", json=data).status_code == 409
    assert any(x["id"]==payment and x["valor"]==40000 for x in api.get("/api/resumen").json()["pagos"])
    assert f"{payment};{key};" in api.get("/api/pagos.csv").text
    for resource, body, ident in [
        ("clientes",dict(nombre="Inactivo", telefono="1111111"),c),
        ("servicios",dict(nombre="Inactivo", precio=1000,minutos=30),s)]:
        assert api.put(f"/api/{resource}/{ident}",json=dict(body,activo=False)).is_success
        assert any(x["id"]==ident and not x["activo"] for x in api.get("/api/"+resource).json())
    assert api.post("/api/citas", json=conflict).status_code==409

def test_validation(api):
    assert api.post("/api/clientes",json=dict(nombre="X",telefono="abc")).status_code==422
    assert api.post("/api/servicios",json=dict(nombre="Test",precio=-1,minutos=0)).status_code==422

