from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class CategoriaBase(BaseModel):
    nombre: str = Field(..., min_length=3, max_length=50)
    descripcion: Optional[str] = Field(None, max_length=200)
    estado_activo: Optional[bool] = True


class CategoriaCreate(CategoriaBase):
    pass


class CategoriaResponse(CategoriaBase):
    id: int
    fecha_creacion: datetime

    model_config = ConfigDict(from_attributes=True)


CategoriaProductoBase = CategoriaBase
CategoriaProductoCreate = CategoriaCreate
CategoriaProductoResponse = CategoriaResponse
