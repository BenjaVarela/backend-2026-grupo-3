import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

import seeders
from app import probar_pedidos
from app.domain.models import Categoria, Cliente, Pedido, Producto


def crear(api, ruta, **datos):
    respuesta = api.post(ruta, json=datos)
    assert respuesta.status_code == 201, respuesta.text
    return respuesta.json()


def test_migraciones_relaciones_y_seeders_repetibles(db, monkeypatch):
    monkeypatch.setattr(seeders, "SessionLocal", db)
    seeders.run_seeders()
    seeders.run_seeders()

    with db() as sesion:
        assert sesion.scalar(select(func.count(Cliente.id))) == 2
        pedidos = sesion.scalars(select(Pedido).order_by(Pedido.id)).all()
        assert len(pedidos) == 2
        pedido = pedidos[0]
        producto = sesion.get(Producto, pedido.producto_id)
        assert pedido in pedido.cliente.pedidos
        assert producto in producto.categoria.productos
        assert len(producto.categoria.productos) == 2
        assert pedido.monto_total == producto.precio * pedido.cantidad

    with pytest.raises(IntegrityError), db.begin() as sesion:
        sesion.add(Producto(nombre="Sin relación válida", precio=500, stock=1, categoria_id=999))
    with db() as sesion:
        assert sesion.scalar(select(func.count(Producto.id))) == 3


def test_categoria_duplicada_se_rechaza_y_se_conserva_el_original(admin, db):
    categoria = crear(admin, "/categorias/", nombre="Bebidas", descripcion="Original")
    respuesta = admin.post("/categorias/", json={"nombre": "Bebidas", "descripcion": "Duplicado"})
    assert respuesta.status_code == 409
    assert respuesta.json()["error"]["code"] == "CONFLICT"
    assert respuesta.json()["error"]["details"] == []
    with db() as sesion:
        filas = sesion.scalars(select(Categoria)).all()
        assert [(fila.id, fila.descripcion) for fila in filas] == [(categoria["id"], "Original")]


def test_crud_categoria_y_cliente_con_paginacion(admin, db):
    categoria = crear(admin, "/categorias/", nombre="Bebidas")
    categoria_ruta = f"/categorias/{categoria['id']}"
    assert admin.get(categoria_ruta).json()["nombre"] == "Bebidas"
    assert admin.put(categoria_ruta, json={"nombre": "Té verde"}).status_code == 200
    assert [fila["nombre"] for fila in admin.get("/categorias/").json()] == ["Té verde"]

    cliente = crear(admin, "/clientes/", nombre="Cliente Uno", email="uno@example.com")
    segundo = crear(admin, "/clientes/", nombre="Cliente Dos", email="dos@example.com")
    ruta = f"/clientes/{segundo['id']}"
    assert admin.get(ruta).json()["email"] == "dos@example.com"
    assert admin.put(ruta, json={"nombre": "Cliente Dos", "email": "dos@example.com", "telefono": "1234"}).is_success
    pagina = admin.get("/clientes/", params={"pagina": 2, "limite": 1}).json()
    assert pagina | {"items": []} == {"items": [], "total": 2, "pagina": 2, "limite": 1, "total_paginas": 2}
    assert [(fila["id"], fila["telefono"]) for fila in pagina["items"]] == [(segundo["id"], "1234")]
    assert admin.delete(ruta).is_success
    assert admin.get(ruta).status_code == 404
    assert admin.delete(categoria_ruta).is_success
    assert admin.get(categoria_ruta).status_code == 404
    with db() as sesion:
        assert sesion.get(Cliente, cliente["id"]).email == "uno@example.com"
        assert sesion.get(Cliente, segundo["id"]) is None
        assert sesion.get(Categoria, categoria["id"]) is None


def test_productos_filtrados_ordenados_y_paginados(admin, db):
    bebidas = crear(admin, "/categorias/", nombre="Bebidas")["id"]
    otros = crear(admin, "/categorias/", nombre="Otros")["id"]
    caro = crear(admin, "/productos/", nombre="Café", precio=2000, stock=5, categoria_id=bebidas)["id"]
    barato = crear(admin, "/productos/", nombre="Té", precio=1000, stock=6, categoria_id=bebidas)["id"]
    crear(admin, "/productos/", nombre="Queque", precio=500, stock=5, categoria_id=otros)

    filtros = {"categoria": bebidas, "ordenar_por": "precio", "pagina": 1, "limite": 1}
    for direccion, esperado in [("asc", barato), ("desc", caro)]:
        pagina = admin.get("/productos/", params={**filtros, "direccion": direccion}).json()
        assert [fila["id"] for fila in pagina["items"]] == [esperado]
        assert pagina | {"items": []} == {"items": [], "total": 2, "pagina": 1, "limite": 1, "total_paginas": 2}

    invalidos = admin.get("/productos/", params={"ordenar_por": "color"})
    assert invalidos.status_code == 422
    assert invalidos.json()["error"]["code"] == "UNPROCESSABLE_ENTITY"
    ruta = f"/productos/{barato}"
    assert admin.put(ruta, json={"categoria_id": 999}).status_code == 400
    assert admin.put(ruta, json={"categoria_id": None, "stock": 8}).status_code == 200
    assert admin.get(ruta).json()["categoria_id"] is None
    with db() as sesion:
        producto = sesion.get(Producto, barato)
        assert (producto.stock, producto.categoria_id) == (8, None)
    assert admin.delete(ruta).is_success
    assert admin.get(ruta).status_code == 404


def test_pedido_persiste_y_los_intentos_rechazados_conservan_el_stock(admin, db):
    cliente_id = crear(admin, "/clientes/", nombre="Cliente Uno", email="uno@example.com")["id"]
    categoria = crear(admin, "/categorias/", nombre="Bebidas")["id"]
    producto_id = crear(admin, "/productos/", nombre="Café", precio=1500, stock=3, categoria_id=categoria)["id"]
    datos = {"cliente_id": cliente_id, "producto_id": producto_id, "cantidad": 2}
    pedido = crear(admin, "/pedidos/", **datos)
    assert (pedido["monto_total"], pedido["estado"]) == (3000, "pendiente")
    pedido_id = pedido["id"]

    for cambios, codigo in [({"cliente_id": 999}, 404), ({"producto_id": 999}, 404), ({"cantidad": 0}, 422), ({}, 409)]:
        respuesta = admin.post("/pedidos/", json=datos | cambios)
        assert respuesta.status_code == codigo
        with db() as sesion:
            assert sesion.get(Producto, producto_id).stock == 1
            assert sesion.scalar(select(func.count(Pedido.id))) == 1
            assert sesion.get(Pedido, pedido_id).monto_total == 3000

    ruta = f"/pedidos/{pedido_id}"
    assert admin.get(ruta).json() == pedido
    assert admin.get(f"/clientes/{cliente_id}/pedidos").json() == [pedido]
    pagado = admin.patch(f"{ruta}/estado", params={"estado": "pagado"}).json()
    assert pagado == pedido | {"estado": "pagado"}
    assert admin.get("/pedidos/", params={"estado": "pendiente"}).json() == []
    assert admin.get("/pedidos/", params={"estado": "pagado"}).json() == [pagado]
    with db() as sesion:
        assert sesion.get(Pedido, pedido_id).estado == "pagado"
    assert admin.delete(ruta).is_success
    assert admin.get(ruta).status_code == 404


def test_pedidos_concurrentes_y_rollback_en_postgresql(db, monkeypatch):
    monkeypatch.setattr(probar_pedidos, "SessionLocal", db)
    with db.begin() as sesion:
        sesion.add(Cliente(nombre="Concurrencia", email="concurrencia@example.com"))
    probar_pedidos.probar_pedidos()


def test_pedidos_filtrados_ordenados_y_paginados(admin):
    cliente_id = crear(admin, "/clientes/", nombre="Cliente Uno", email="uno@example.com")["id"]
    categoria_id = crear(admin, "/categorias/", nombre="Bebidas")["id"]
    producto_id = crear(admin, "/productos/", nombre="Café", precio=1500, stock=10, categoria_id=categoria_id)["id"]
    datos = {"cliente_id": cliente_id, "producto_id": producto_id}
    menor = crear(admin, "/pedidos/", **datos, cantidad=1)
    mayor = crear(admin, "/pedidos/", **datos, cantidad=2)
    pagado = crear(admin, "/pedidos/", **datos, cantidad=3)
    assert admin.patch(f"/pedidos/{pagado['id']}/estado", params={"estado": "pagado"}).is_success

    assert admin.get("/pedidos/", params={"estado": "pendiente"}).json() == [menor, mayor]
    filtros = {"estado": "pendiente", "ordenar_por": "monto_total", "direccion": "desc", "limite": 1}
    assert admin.get("/pedidos/", params=filtros).json() == {
        "items": [mayor],
        "total": 2,
        "pagina": 1,
        "limite": 1,
        "total_paginas": 2,
    }
    assert admin.get("/pedidos/", params=filtros | {"pagina": 2}).json()["items"] == [menor]
    assert admin.get("/pedidos/", params=filtros | {"pagina": 3}).json()["items"] == []
    assert admin.get("/pedidos/", params=filtros | {"ordenar_por": "color"}).status_code == 422


def test_openapi_describe_los_errores_reales(admin):
    contrato = admin.get("/openapi.json").json()
    operaciones = contrato["paths"]
    for ruta, metodo, codigo in [
        ("/auth/registro", "post", "422"),
        ("/categorias/{categoria_id}", "get", "404"),
        ("/pedidos/", "get", "403"),
        ("/pedidos/", "get", "422"),
    ]:
        esquema = operaciones[ruta][metodo]["responses"][codigo]["content"]["application/json"]["schema"]
        assert esquema["$ref"] == "#/components/schemas/RespuestaError"
