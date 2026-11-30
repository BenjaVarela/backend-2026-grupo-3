from pydantic import BaseModel, ConfigDict, Field


class ProductoBase(BaseModel):
    nombre: str = Field(..., min_length=1)
    precio: float = Field(..., gt=0)
    stock: int = Field(..., ge=0)
    categoria_id: int = Field(..., gt=0)


class ProductoCreate(ProductoBase):
    model_config = ConfigDict(
        json_schema_extra={"examples": [{"nombre": "Café", "precio": 1500, "stock": 8, "categoria_id": 1}]}
    )


class ProductoUpdate(BaseModel):
    nombre: str | None = Field(None, min_length=1)
    precio: float | None = Field(None, gt=0)
    stock: int | None = Field(None, ge=0)
    categoria_id: int | None = Field(None, gt=0)
    model_config = ConfigDict(json_schema_extra={"examples": [{"precio": 1600, "stock": 12}]})


class ProductoResponse(ProductoBase):
    categoria_id: int | None = None
    id: int
    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={"examples": [{"id": 1, "nombre": "Café", "precio": 1500, "stock": 8, "categoria_id": 1}]},
    )


class ProductoPagina(BaseModel):
    items: list[ProductoResponse]
    total: int
    pagina: int
    limite: int
    total_paginas: int
    model_config = {
        "json_schema_extra": {
            "example": {
                "items": [{"id": 3, "nombre": "Café americano", "precio": 1200.0, "stock": 20, "categoria_id": 1}],
                "total": 3,
                "pagina": 1,
                "limite": 1,
                "total_paginas": 3,
            }
        }
    }
