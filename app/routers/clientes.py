import math
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app.dependencies import RESPUESTAS_ADMIN, requiere_admin
from app.excepciones import RESPUESTA_VALIDACION
from app.schemas.cliente import ClienteCreate, ClienteResponse, ClientePagina
from app.schemas.pedido import PedidoResponse
from app.repositories.clientes_repository import ClientesRepositorio
from app.repositories.pedidos_repository import PedidosRepositorio

router = APIRouter(
    prefix="/clientes", tags=["Clientes"], dependencies=[Depends(requiere_admin)], responses=RESPUESTAS_ADMIN
)

@router.post("/", response_model=ClienteResponse, status_code=201)
def crear_cliente(cliente: ClienteCreate, db: Session = Depends(get_db)):
    repo = ClientesRepositorio(db)
    return repo.guardar(cliente.model_dump())

@router.get(
    "/",
    response_model=ClientePagina,
    summary="Listar clientes",
    description="Ejemplo con paginación: /clientes/?pagina=1&limite=10",
    responses={422: RESPUESTA_VALIDACION},
)
def listar_clientes(
    pagina: int = Query(1, ge=1),
    limite: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    repo = ClientesRepositorio(db)
    items, total = repo.obtener_con_paginacion(pagina=pagina, limite=limite)
    total_paginas = math.ceil(total / limite) if total > 0 else 1

    return {
        "items": items,
        "total": total,
        "pagina": pagina,
        "limite": limite,
        "total_paginas": total_paginas,
    }

@router.get("/{cliente_id}", response_model=ClienteResponse)
def obtener_cliente(cliente_id: int, db: Session = Depends(get_db)):
    repo = ClientesRepositorio(db)
    cliente = repo.obtener_por_id(cliente_id)
    if not cliente:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")
    return cliente

@router.get("/{cliente_id}/pedidos", response_model=list[PedidoResponse])
def obtener_pedidos_de_cliente(cliente_id: int, db: Session = Depends(get_db)):
    clientes_repo = ClientesRepositorio(db)
    pedidos_repo = PedidosRepositorio(db)
    
    cliente = clientes_repo.obtener_por_id(cliente_id)
    if not cliente:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")
        
    todos = pedidos_repo.obtener_todas()
    return [p for p in todos if p.cliente_id == cliente_id]

@router.put("/{cliente_id}", response_model=ClienteResponse)
def actualizar_cliente(cliente_id: int, cliente: ClienteCreate, db: Session = Depends(get_db)):
    repo = ClientesRepositorio(db)
    actualizado = repo.actualizar(cliente_id, cliente.model_dump())
    if not actualizado:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")
    return actualizado

@router.delete("/{cliente_id}", status_code=200)
def eliminar_cliente(cliente_id: int, db: Session = Depends(get_db)):
    repo = ClientesRepositorio(db)
    if not repo.eliminar(cliente_id):
        raise HTTPException(status_code=404, detail="Cliente no encontrado")
    
    return {
        "mensaje": f"Cliente con ID {cliente_id} eliminado exitosamente",
        "estado": "success"
    }
