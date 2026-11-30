from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest.mock import patch

from fastapi import HTTPException
from sqlalchemy import select

from app.database import SessionLocal
from app.domain.models import Cliente, Pedido, Producto
from app.schemas.pedido import PedidoCreate
from app.services import pedido_service


def pedir(cliente_id: int, producto_id: int, inicio: Barrier) -> int:
    with SessionLocal() as db:
        inicio.wait(timeout=10)
        try:
            pedido_service.crear_pedido_servicio(
                PedidoCreate(cliente_id=cliente_id, producto_id=producto_id, cantidad=1), db
            )
        except HTTPException as exc:
            return exc.status_code
    return 201


def probar_pedidos():
    with SessionLocal.begin() as db:
        cliente_id = db.scalar(select(Cliente.id).order_by(Cliente.id).limit(1))
        if cliente_id is None:
            raise RuntimeError("Carga los datos de demostración antes de probar pedidos.")
        producto_concurrencia = Producto(nombre="Prueba de concurrencia", precio=1000, stock=1)
        producto_rollback = Producto(nombre="Prueba de rollback", precio=500, stock=5)
        db.add_all([producto_concurrencia, producto_rollback])
        db.flush()
        producto_id = producto_concurrencia.id
        rollback_id = producto_rollback.id

    inicio = Barrier(2)
    with ThreadPoolExecutor(max_workers=2) as hilos:
        solicitudes = [hilos.submit(pedir, cliente_id, producto_id, inicio) for _ in range(2)]
        resultados = sorted(solicitud.result() for solicitud in solicitudes)

    with SessionLocal() as db:
        stock = db.get(Producto, producto_id).stock
        pedidos = db.query(Pedido).filter_by(producto_id=producto_id).count()

    assert (resultados, stock, pedidos) == ([201, 409], 0, 1), (resultados, stock, pedidos)
    print("Pedidos simultáneos:", resultados, "stock:", stock, "pedidos:", pedidos)

    with (
        patch.object(
            pedido_service.PedidosRepositorio, "guardar", side_effect=RuntimeError("fallo forzado")
        ) as guardar,
        SessionLocal() as db,
    ):
        try:
            pedido_service.crear_pedido_servicio(
                PedidoCreate(cliente_id=cliente_id, producto_id=rollback_id, cantidad=2), db
            )
        except HTTPException as exc:
            assert exc.status_code == 500, exc.status_code
        else:
            raise AssertionError("El pedido debía fallar al guardar.")
        guardar.assert_called_once()

    with SessionLocal() as db:
        stock = db.get(Producto, rollback_id).stock
        pedidos = db.query(Pedido).filter_by(producto_id=rollback_id).count()

    assert (stock, pedidos) == (5, 0), (stock, pedidos)
    print("Tras el fallo forzado, stock:", stock, "pedidos:", pedidos)


if __name__ == "__main__":
    probar_pedidos()
