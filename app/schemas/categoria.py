from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class CategoriaBase(BaseModel):
    nombre: str = Field(..., min_length=3, max_length=50)
    descripcion: Optional[str] = Field(None, max_length=200)
    estado_activo: Optional[bool] = True


class CategoriaCreate(CategoriaBase):
    model_config = ConfigDict(json_schema_extra={"examples": [{"nombre": "Bebidas", "descripcion": "Cafés y tés"}]})


class CategoriaResponse(CategoriaBase):
    id: int
    fecha_creacion: datetime

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "examples": [
                {
                    "id": 1,
                    "nombre": "Bebidas",
                    "descripcion": "Cafés y tés",
                    "estado_activo": True,
                    "fecha_creacion": "2026-11-30T12:00:00",
                }
            ]
        },
    )


CategoriaProductoBase = CategoriaBase
CategoriaProductoCreate = CategoriaCreate
CategoriaProductoResponse = CategoriaResponse
