from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator

class Item(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    nombre: str = Field(min_length=2, max_length=100)
    activo: bool = True

class ClientIn(Item):
    telefono: str = Field(pattern=r"^[0-9]{7,15}$")

class ServiceIn(Item):
    descripcion: str = Field(max_length=400, default="")
    minutos: int = Field(gt=0, le=720)
    precio: int = Field(gt=0, le=999999999)

class BookingIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    cliente: int = Field(gt=0, le=2147483647)
    servicio: int = Field(gt=0, le=2147483647)
    inicio: datetime
    estado: Literal["pendiente","confirmada","completada","cancelada"]

    @field_validator("inicio", mode="before")
    @classmethod
    def iso(cls, value):
        if not isinstance(value, str) or "T" not in value:
            raise ValueError("Fecha inválida")
        return value

    @field_validator("inicio")
    @classmethod
    def local(cls, value):
        if value.tzinfo or value.second or value.microsecond or not 1000 <= value.year < 9999:
            raise ValueError("Usa fecha y hora local de Bogotá con precisión de minutos")
        return value

class PaymentIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    cita: int = Field(gt=0, le=2147483647)
    metodo: Literal["efectivo","transferencia","tarjeta"]

