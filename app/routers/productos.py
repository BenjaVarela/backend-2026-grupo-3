import math
from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import RESPUESTA_401, RESPUESTAS_ADMIN, requiere_admin, usuario_actual
from app.excepciones import (
    RESPUESTA_INTEGRIDAD,
    RESPUESTA_NO_ENCONTRADO,
    RESPUESTA_VALIDACION,
    EliminacionResponse,
    RespuestaError,
)
from app.repositories.categorias_repository import CategoriasRepositorio
from app.repositories.productos_repository import ProductosRepositorio
from app.schemas.producto import ProductoCreate, ProductoPagina, ProductoResponse, ProductoUpdate

router = APIRouter(prefix="/productos", tags=["Productos"])
RESPUESTA_CATEGORIA_INVALIDA = {"model": RespuestaError, "description": "La categoría indicada no existe."}


@router.post(
    "/",
    response_model=ProductoResponse,
    status_code=201,
    dependencies=[Depends(requiere_admin)],
    responses={
        **RESPUESTAS_ADMIN,
        400: RESPUESTA_CATEGORIA_INVALIDA,
        409: RESPUESTA_INTEGRIDAD,
        422: RESPUESTA_VALIDACION,
    },
)
def crear_producto(producto: ProductoCreate, db: Session = Depends(get_db)):
    """Agrega un producto a una categoría existente con su precio y stock inicial."""
    repo = ProductosRepositorio(db)
    categorias_repo = CategoriasRepositorio(db)

    categoria = categorias_repo.obtener_por_id(producto.categoria_id)
    if not categoria:
        raise HTTPException(status_code=400, detail="Categoría no existe.")
    return repo.guardar(producto.model_dump())


@router.get(
    "/",
    response_model=ProductoPagina,
    summary="Listar productos",
    description="Ejemplo con filtro, orden y paginación: /productos/?categoria=1&ordenar_por=precio&direccion=asc&pagina=1&limite=1",
    dependencies=[Depends(usuario_actual)],
    responses={**RESPUESTA_401, 422: RESPUESTA_VALIDACION},
)
def listar_productos(
    categoria: Optional[int] = Query(None, description="Filtrar por ID de categoría"),
    ordenar_por: Optional[Literal["id", "nombre", "precio", "stock"]] = Query(None, description="Campo para ordenar"),
    direccion: str = Query("asc", pattern="^(asc|desc)$"),
    pagina: int = Query(1, ge=1),
    limite: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    repo = ProductosRepositorio(db)
    items, total = repo.obtener_con_filtros_y_paginacion(
        categoria_id=categoria, ordenar_por=ordenar_por, direccion=direccion, pagina=pagina, limite=limite
    )

    total_paginas = math.ceil(total / limite) if total > 0 else 1

    return {"items": items, "total": total, "pagina": pagina, "limite": limite, "total_paginas": total_paginas}


@router.get(
    "/{producto_id}",
    response_model=ProductoResponse,
    dependencies=[Depends(usuario_actual)],
    responses={**RESPUESTA_401, 404: RESPUESTA_NO_ENCONTRADO, 422: RESPUESTA_VALIDACION},
)
def obtener_producto(producto_id: int, db: Session = Depends(get_db)):
    """Consulta un producto por identificador."""
    repo = ProductosRepositorio(db)
    producto = repo.obtener_por_id(producto_id)
    if not producto:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    return producto


@router.put(
    "/{producto_id}",
    response_model=ProductoResponse,
    dependencies=[Depends(requiere_admin)],
    responses={
        **RESPUESTAS_ADMIN,
        400: RESPUESTA_CATEGORIA_INVALIDA,
        404: RESPUESTA_NO_ENCONTRADO,
        409: RESPUESTA_INTEGRIDAD,
        422: RESPUESTA_VALIDACION,
    },
)
def actualizar_producto(producto_id: int, producto: ProductoUpdate, db: Session = Depends(get_db)):
    """Modifica los campos enviados de un producto. Una categoría nula quita su asociación."""
    repo = ProductosRepositorio(db)
    categorias_repo = CategoriasRepositorio(db)
    datos = producto.model_dump(exclude_unset=True)

    if "categoria_id" in datos and datos["categoria_id"] is not None:
        if not categorias_repo.obtener_por_id(datos["categoria_id"]):
            raise HTTPException(status_code=400, detail="Categoría no existe.")

    actualizado = repo.actualizar(producto_id, datos)
    if not actualizado:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    return actualizado


@router.delete(
    "/{producto_id}",
    response_model=EliminacionResponse,
    dependencies=[Depends(requiere_admin)],
    responses={**RESPUESTAS_ADMIN, 404: RESPUESTA_NO_ENCONTRADO, 409: RESPUESTA_INTEGRIDAD, 422: RESPUESTA_VALIDACION},
)
def eliminar_producto(producto_id: int, db: Session = Depends(get_db)):
    """Elimina un producto y confirma la operación."""
    repo = ProductosRepositorio(db)
    if not repo.eliminar(producto_id):
        raise HTTPException(status_code=404, detail="Producto no encontrado")

    return {"mensaje": f"Producto con ID {producto_id} eliminado exitosamente", "estado": "success"}
