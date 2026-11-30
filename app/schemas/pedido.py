from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


class EstadoPedido(str, Enum):
    pendiente = "pendiente"
    pagado = "pagado"
    entregado = "entregado"
    cancelado = "cancelado"


class PedidoBase(BaseModel):
    cliente_id: int = Field(..., gt=0, description="ID del cliente debe ser mayor a 0")
    producto_id: int = Field(..., gt=0)
    cantidad: int = Field(..., gt=0, le=100, description="La cantidad debe ser entre 1 y 100")
    estado: EstadoPedido = Field(default=EstadoPedido.pendiente)


class PedidoCreate(PedidoBase):
    model_config = {"json_schema_extra": {"example": {"cliente_id": 1, "producto_id": 1, "cantidad": 2}}}


class PedidoResponse(PedidoBase):
    cliente_id: int | None = Field(..., gt=0)
    producto_id: int | None = Field(..., gt=0)
    id: int
    monto_total: float
    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "examples": [
                {"id": 1, "cliente_id": 1, "producto_id": 1, "cantidad": 2, "estado": "pendiente", "monto_total": 3000}
            ]
        },
    )


class PedidoPagina(BaseModel):
    items: list[PedidoResponse]
    total: int
    pagina: int
    limite: int
    total_paginas: int
    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "items": [
                        {
                            "id": 1,
                            "cliente_id": 1,
                            "producto_id": 1,
                            "cantidad": 2,
                            "estado": "pendiente",
                            "monto_total": 3000,
                        }
                    ],
                    "total": 1,
                    "pagina": 1,
                    "limite": 20,
                    "total_paginas": 1,
                }
            ]
        }
    )
