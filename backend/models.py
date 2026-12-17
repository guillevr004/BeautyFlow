from datetime import datetime
from zoneinfo import ZoneInfo
from sqlalchemy import Column, Integer, String, Boolean, ForeignKey, DateTime
from sqlalchemy.orm import DeclarativeBase, Session

from config import database
from sqlalchemy.exc import IntegrityError
engine = database()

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
    # El DDL de TiDB se aplica fuera de la transacción de datos de muestra.
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        if db.get(Agenda, 1) is not None:
            return
        db.add(Agenda(id=1))
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            # Otro arranque pudo crear la fila entre la consulta y el INSERT.
            if db.get(Agenda, 1) is None:
                raise
