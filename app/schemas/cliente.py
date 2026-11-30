from typing import Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class ClienteBase(BaseModel):
    nombre: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    telefono: Optional[str] = Field(None, max_length=20)
    direccion: Optional[str] = Field(None, max_length=200)


class ClienteCreate(ClienteBase):
    model_config = ConfigDict(
        json_schema_extra={"examples": [{"nombre": "Cliente de prueba", "email": "cliente@example.com"}]}
    )


class ClienteResponse(ClienteBase):
    id: int

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={"examples": [{"id": 1, "nombre": "Cliente de prueba", "email": "cliente@example.com"}]},
    )


class ClientePagina(BaseModel):
    items: list[ClienteResponse]
    total: int
    pagina: int
    limite: int
    total_paginas: int
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "items": [{"id": 1, "nombre": "Cliente de prueba", "email": "cliente@example.com"}],
                    "total": 1,
                    "pagina": 1,
                    "limite": 20,
                    "total_paginas": 1,
                }
            ]
        }
    )
