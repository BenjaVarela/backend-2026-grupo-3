from sqlalchemy.orm import Session

from app.domain.models import Pedido


class PedidosRepositorio:
    def __init__(self, db: Session):
        self.db = db

    def obtener_todas(self, *, estado: str | None = None, cliente_id: int | None = None):
        return self._consulta(estado=estado, cliente_id=cliente_id).order_by(Pedido.id).all()

    def _consulta(self, *, estado: str | None = None, cliente_id: int | None = None):
        consulta = self.db.query(Pedido)
        if estado is not None:
            consulta = consulta.filter(Pedido.estado == estado)
        if cliente_id is not None:
            consulta = consulta.filter(Pedido.cliente_id == cliente_id)
        return consulta

    def obtener_pagina(self, *, estado: str | None, ordenar_por: str, direccion: str, pagina: int, limite: int):
        consulta = self._consulta(estado=estado)
        total = consulta.count()
        columna = {"id": Pedido.id, "cantidad": Pedido.cantidad, "monto_total": Pedido.monto_total}[ordenar_por]
        orden = columna.desc() if direccion == "desc" else columna.asc()
        items = consulta.order_by(orden, Pedido.id.asc()).offset((pagina - 1) * limite).limit(limite).all()
        return items, total

    def obtener_por_id(self, pedido_id: int):
        return self.db.query(Pedido).filter(Pedido.id == pedido_id).first()

    def guardar(self, datos: dict, *, commit: bool = True):
        nuevo = Pedido(**datos)
        self.db.add(nuevo)

        if commit:
            self.db.commit()
            self.db.refresh(nuevo)
        else:
            self.db.flush()

        return nuevo

    def actualizar(self, pedido_id: int, datos: dict):
        pedido = self.obtener_por_id(pedido_id)
        if not pedido:
            return None
        for key, value in datos.items():
            setattr(pedido, key, value)
        self.db.commit()
        self.db.refresh(pedido)
        return pedido

    def eliminar(self, pedido_id: int):
        pedido = self.obtener_por_id(pedido_id)
        if not pedido:
            return False
        self.db.delete(pedido)
        self.db.commit()
        return True
