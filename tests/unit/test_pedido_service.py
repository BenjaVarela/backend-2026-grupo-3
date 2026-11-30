from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from sqlalchemy.exc import IntegrityError

from app.domain.pedidos import ConflictoPedido, ReferenciaPedidoInexistente
from app.schemas.pedido import PedidoCreate
from app.services import pedido_service


@pytest.fixture
def pedido(monkeypatch):
    db, clientes, productos, pedidos = (MagicMock() for _ in range(4))
    monkeypatch.setattr(pedido_service, "ClientesRepositorio", lambda _: clientes)
    monkeypatch.setattr(pedido_service, "ProductosRepositorio", lambda _: productos)
    monkeypatch.setattr(pedido_service, "PedidosRepositorio", lambda _: pedidos)
    clientes.obtener_por_id.return_value = SimpleNamespace(id=1)
    productos.obtener_bloqueado.return_value = SimpleNamespace(id=2, precio=750, stock=5)
    pedidos.guardar.side_effect = lambda datos, **_: SimpleNamespace(id=3, **datos)
    return db, clientes, productos, pedidos


def test_pedido_calcula_monto_y_confirma_stock_y_pedido_juntos(pedido):
    db, _, productos, pedidos = pedido
    datos = PedidoCreate(cliente_id=1, producto_id=2, cantidad=2)
    resultado = pedido_service.crear_pedido_servicio(datos, db)

    esperado = {"cliente_id": 1, "producto_id": 2, "cantidad": 2, "monto_total": 1500, "estado": "pendiente"}
    assert resultado == {"id": 3, **esperado}
    productos.obtener_bloqueado.assert_called_once_with(2)
    productos.actualizar.assert_called_once_with(2, {"stock": 3}, commit=False)
    pedidos.guardar.assert_called_once_with(esperado, commit=False)
    db.commit.assert_called_once_with()


@pytest.mark.parametrize(
    "caso, error_esperado",
    [("cliente", ReferenciaPedidoInexistente), ("producto", ReferenciaPedidoInexistente), ("stock", ConflictoPedido)],
)
def test_pedido_rechazado_no_escribe_stock_ni_pedido(pedido, caso, error_esperado):
    db, clientes, productos, pedidos = pedido
    if caso == "cliente":
        clientes.obtener_por_id.return_value = None
    elif caso == "producto":
        productos.obtener_bloqueado.return_value = None
    else:
        productos.obtener_bloqueado.return_value.stock = 1

    with pytest.raises(error_esperado):
        pedido_service.crear_pedido_servicio(PedidoCreate(cliente_id=1, producto_id=2, cantidad=2), db)

    productos.actualizar.assert_not_called()
    pedidos.guardar.assert_not_called()
    db.commit.assert_not_called()


def test_error_de_integridad_revierte_el_pedido(pedido):
    db, _, _, pedidos = pedido
    pedidos.guardar.side_effect = IntegrityError(None, None, RuntimeError())

    with pytest.raises(ConflictoPedido):
        pedido_service.crear_pedido_servicio(PedidoCreate(cliente_id=1, producto_id=2, cantidad=2), db)

    db.rollback.assert_called_once_with()
    db.commit.assert_not_called()
