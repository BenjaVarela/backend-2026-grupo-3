from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import RESPUESTAS_ADMIN, requiere_admin
from app.domain.pedidos import ConflictoPedido, PersistenciaPedidoFallida, ReferenciaPedidoInexistente
from app.excepciones import RESPUESTA_NO_ENCONTRADO, RESPUESTA_VALIDACION, EliminacionResponse, RespuestaError
from app.repositories.pedidos_repository import PedidosRepositorio
from app.schemas.pedido import EstadoPedido, PedidoCreate, PedidoPagina, PedidoResponse
from app.services.pedido_service import crear_pedido_servicio

router = APIRouter(
    prefix="/pedidos", tags=["Pedidos"], dependencies=[Depends(requiere_admin)], responses=RESPUESTAS_ADMIN
)


@router.post(
    "/",
    response_model=PedidoResponse,
    status_code=201,
    summary="Crear pedido",
    responses={
        404: {"model": RespuestaError, "description": "Cliente o producto no encontrado."},
        409: {
            "model": RespuestaError,
            "description": "Stock insuficiente o conflicto de integridad al guardar el pedido.",
        },
        422: RESPUESTA_VALIDACION,
        500: {"model": RespuestaError, "description": "El pedido no se pudo guardar y se revirtió la transacción."},
    },
)
def crear_pedido(pedido: PedidoCreate, db: Session = Depends(get_db)):
    """Registra un pedido pendiente y actualiza el stock en la misma transacción."""
    try:
        return crear_pedido_servicio(pedido, db)
    except ReferenciaPedidoInexistente as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except ConflictoPedido as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    except PersistenciaPedidoFallida as error:
        raise HTTPException(status_code=500, detail=str(error)) from error


@router.get(
    "/",
    response_model=list[PedidoResponse] | PedidoPagina,
    responses={422: RESPUESTA_VALIDACION},
    description=(
        "Filtra por estado. Si se indica página, límite, campo o dirección de orden, devuelve una página con "
        "metadatos calculados sobre los pedidos filtrados. Ejemplo: "
        "/pedidos/?estado=pendiente&ordenar_por=monto_total&direccion=desc&pagina=1&limite=10. "
        "Sin parámetros de paginación u orden, devuelve la lista."
    ),
)
def listar_pedidos(
    estado: EstadoPedido | None = Query(None, description="Estado del pedido"),
    ordenar_por: Literal["id", "cantidad", "monto_total"] | None = Query(None, description="Campo de orden"),
    direccion: Literal["asc", "desc"] | None = Query(None, description="Dirección del orden"),
    pagina: int | None = Query(None, ge=1, description="Número de página. Por defecto, 1"),
    limite: int | None = Query(None, ge=1, le=100, description="Tamaño de página. Por defecto, 20"),
    db: Session = Depends(get_db),
):
    repo = PedidosRepositorio(db)
    estado_filtrado = estado.value if estado is not None else None
    if all(valor is None for valor in (ordenar_por, direccion, pagina, limite)):
        return repo.obtener_todas(estado=estado_filtrado)

    pagina = pagina or 1
    limite = limite or 20
    items, total = repo.obtener_pagina(
        estado=estado_filtrado,
        ordenar_por=ordenar_por or "id",
        direccion=direccion or "asc",
        pagina=pagina,
        limite=limite,
    )
    return {
        "items": items,
        "total": total,
        "pagina": pagina,
        "limite": limite,
        "total_paginas": max(1, (total + limite - 1) // limite),
    }


@router.get(
    "/{pedido_id}", response_model=PedidoResponse, responses={404: RESPUESTA_NO_ENCONTRADO, 422: RESPUESTA_VALIDACION}
)
def obtener_pedido(pedido_id: int, db: Session = Depends(get_db)):
    """Consulta un pedido por identificador."""
    repo = PedidosRepositorio(db)
    pedido = repo.obtener_por_id(pedido_id)
    if not pedido:
        raise HTTPException(status_code=404, detail="Pedido no encontrado")
    return pedido


@router.patch(
    "/{pedido_id}/estado",
    response_model=PedidoResponse,
    responses={404: RESPUESTA_NO_ENCONTRADO, 422: RESPUESTA_VALIDACION},
)
def actualizar_estado_pedido(pedido_id: int, estado: EstadoPedido, db: Session = Depends(get_db)):
    """Actualiza el estado del pedido con el valor indicado en la consulta."""
    repo = PedidosRepositorio(db)
    pedido = repo.obtener_por_id(pedido_id)
    if not pedido:
        raise HTTPException(status_code=404, detail="Pedido no encontrado")

    return repo.actualizar(pedido_id, {"estado": estado.value})


@router.delete(
    "/{pedido_id}",
    response_model=EliminacionResponse,
    responses={404: RESPUESTA_NO_ENCONTRADO, 422: RESPUESTA_VALIDACION},
)
def eliminar_pedido(pedido_id: int, db: Session = Depends(get_db)):
    """Elimina un pedido y confirma la operación."""
    repo = PedidosRepositorio(db)
    if not repo.eliminar(pedido_id):
        raise HTTPException(status_code=404, detail="Pedido no encontrado")

    return {"mensaje": f"Pedido con ID {pedido_id} eliminado exitosamente", "estado": "success"}
