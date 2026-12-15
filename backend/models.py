import os
from datetime import datetime
from zoneinfo import ZoneInfo
from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import Column, Integer, String, Boolean, ForeignKey, DateTime, create_engine, URL
from sqlalchemy.orm import DeclarativeBase, Session

load_dotenv(Path(__file__).resolve().parents[1] / ".env")
engine = create_engine(URL.create("mysql+pymysql", username=os.environ["DB_USER"],
    password=os.environ["DB_PASSWORD"], host="127.0.0.1",
    port=int(os.getenv("DB_PORT","3306")), database="beautyflow"), pool_pre_ping=True)

def now():
    return datetime.now(ZoneInfo("America/Bogota")).replace(tzinfo=None, microsecond=0)

def session():
    with Session(engine, expire_on_commit=False) as db:
        yield db

class Base(DeclarativeBase):
    id = Column(Integer, primary_key=True)

class Client(Base):
    __tablename__ = "clientes"
    nombre = Column(String(100), nullable=False)
    telefono = Column(String(15), nullable=False)
    activo = Column(Boolean, nullable=False, default=True)

class Service(Base):
    __tablename__ = "servicios"
    nombre = Column(String(100), nullable=False)
    descripcion = Column(String(400), nullable=False)
    precio = Column(Integer, nullable=False)
    minutos = Column(Integer, nullable=False)
    activo = Column(Boolean, nullable=False, default=True)

class Booking(Base):
    __tablename__ = "citas"
    cliente = Column(ForeignKey("clientes.id"), nullable=False)
    servicio = Column(ForeignKey("servicios.id"), nullable=False)
    inicio = Column(DateTime, nullable=False, index=True)
    fin = Column(DateTime, nullable=False)
    precio = Column(Integer, nullable=False)
    estado = Column(String(15), nullable=False)

class Payment(Base):
    __tablename__ = "pagos"
    cita = Column(ForeignKey("citas.id"), nullable=False, unique=True)
    fecha = Column(DateTime, nullable=False)
    valor = Column(Integer, nullable=False)
    metodo = Column(String(20), nullable=False)

class Agenda(Base):
    __tablename__ = "agenda"
    demo = Column(Boolean, nullable=False, default=False)

def initialize():
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        if not db.get(Agenda, 1):
            db.add(Agenda(id=1))
            db.commit()

