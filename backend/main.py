import csv
import io
import os
from config import public, write_key, origins
from protection import protect
from contextlib import asynccontextmanager
from datetime import timedelta
from typing import Annotated
from fastapi import FastAPI, Depends, HTTPException, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from models import Client, Service, Booking, Payment, Agenda, initialize, now, session
from schemas import ClientIn, ServiceIn, BookingIn, PaymentIn

@asynccontextmanager
async def lifespan(app):
    try:
        initialize()
        if public and os.getenv("SEED_DEMO") == "true":
            from seed import seed
            from models import engine
            with Session(engine) as db:
                seed(db)
    except SQLAlchemyError:
        if public:
            raise RuntimeError("No se pudo iniciar TiDB. Revisa red, TLS, usuario y permisos.") from None
        raise
    yield

app = FastAPI(title="BeautyFlow", lifespan=lifespan,
              openapi_url=None if public else "/openapi.json")
if public:
    protect(app, origins, write_key)
DB = Annotated[Session, Depends(session)]

@app.exception_handler(SQLAlchemyError)
async def database_error(request, exc):
    return JSONResponse({"detail": "La base de datos no está disponible."}, 503)

@app.exception_handler(RequestValidationError)
async def invalid(request, exc):
    field = (exc.errors()[0]["loc"] or ["datos"])[-1]
    return JSONResponse({"detail": f"Revisa el campo {field}."}, status_code=422)

@app.get("/health")
def health(db: DB):
    if not db.get(Agenda, 1):
        raise HTTPException(503, "Agenda no disponible.")
    return {"status":"ok"}

def get(db, model, key):
    if not 0 < key <= 2147483647:
        raise HTTPException(422, "Identificador inválido.")
    obj = db.get(model, key, with_for_update=True)
    if not obj:
        raise HTTPException(404, "Registro inexistente.")
    return obj

def save(db, obj, data):
    if public and isinstance(data, ClientIn) and not data.telefono.startswith("000"):
        raise HTTPException(422, "Usa un teléfono ficticio que comience por 000.")
    for key, value in data.model_dump().items():
        setattr(obj, key, value)
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj

@app.get("/api/clientes")
def clients(db: DB):
    return db.query(Client).order_by(Client.nombre).all()

@app.post("/api/clientes")
def create_client(data: ClientIn, db: DB):
    return save(db, Client(), data)

@app.put("/api/clientes/{key}")
def edit_client(key: int, data: ClientIn, db: DB):
    return save(db, get(db, Client, key), data)

@app.get("/api/servicios")
def services(db: DB):
    return db.query(Service).order_by(Service.nombre).all()

@app.post("/api/servicios")
def create_service(data: ServiceIn, db: DB):
    return save(db, Service(), data)

@app.put("/api/servicios/{key}")
def edit_service(key: int, data: ServiceIn, db: DB):
    return save(db, get(db, Service, key), data)

@app.get("/api/citas")
def bookings(db: DB):
    return db.query(Booking).order_by(Booking.inicio).all()

def reserve(db, data, key=None):
    # Serializa las escrituras de la agenda, incluso cuando está vacía.
    db.get(Agenda, 1, with_for_update=True)
    obj = get(db, Booking, key) if key else Booking()
    if key and db.scalar(select(Payment).where(Payment.cita == key).with_for_update()):
        raise HTTPException(409, "Una cita pagada ya no se puede modificar.")
    client = get(db, Client, data.cliente)
    service = get(db, Service, data.servicio)
    if (not client.activo and obj.cliente != client.id) or (not service.activo and obj.servicio != service.id):
        raise HTTPException(409, "Selecciona un cliente y un servicio activos.")
    if obj.servicio != data.servicio:
        obj.precio = service.precio
        duration = timedelta(minutes=service.minutos)
    else:
        duration = obj.fin - obj.inicio
    obj.fin = data.inicio + duration
    if data.estado != "cancelada" and db.scalar(select(Booking.id).where(
        Booking.id != key, Booking.estado != "cancelada",
        Booking.inicio < obj.fin, Booking.fin > data.inicio).with_for_update()):
        raise HTTPException(409, "El horario se cruza con otra cita. Elige otra hora.")
    return save(db, obj, data)

@app.post("/api/citas")
def create_booking(data: BookingIn, db: DB):
    return reserve(db, data)

@app.put("/api/citas/{key}")
def edit_booking(key: int, data: BookingIn, db: DB):
    return reserve(db, data, key)

@app.get("/api/pagos")
def payments(db: DB):
    return db.query(Payment).order_by(Payment.fecha.desc()).all()

@app.post("/api/pagos")
def pay(data: PaymentIn, db: DB):
    db.get(Agenda, 1, with_for_update=True)
    obj = get(db, Booking, data.cita)
    if obj.estado != "completada":
        raise HTTPException(409, "Completa la cita antes de cobrar.")
    if db.scalar(select(Payment).where(Payment.cita == data.cita).with_for_update()):
        raise HTTPException(409, "Esta cita ya tiene un pago.")
    return save(db, Payment(fecha=now(), valor=obj.precio), data)

@app.get("/api/pagos.csv")
def report(db: DB):
    stream = io.StringIO()
    writer = csv.writer(stream, delimiter=";")
    writer.writerow(["Pago","Cita","Fecha","Método","Valor COP"])
    for p in payments(db):
        writer.writerow([p.id,p.cita,p.fecha,p.metodo,p.valor])
    return Response("\ufeff" + stream.getvalue(), media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=ingresos-beautyflow.csv"})

@app.get("/api/resumen")
def summary(db: DB):
    return dict(ahora=now(), clientes=clients(db), servicios=services(db),
                citas=bookings(db), pagos=payments(db))

