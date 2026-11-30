import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app import database
from app.config import jwt_secret
from app.domain.auth import Rol
from app.infrastructure.security import TokensJWT
from app.main import app
from app.services.auth_service import registrar_usuario

CLAVE = "clave de integracion 123"


@pytest.fixture
def db(sesiones, monkeypatch):
    nombres = ", ".join(f'"{tabla.name}"' for tabla in database.Base.metadata.sorted_tables)
    with sesiones.begin() as sesion:
        sesion.execute(text(f"TRUNCATE {nombres} RESTART IDENTITY"))
    monkeypatch.setattr(database, "SessionLocal", sesiones)
    return sesiones


@pytest.fixture
def cliente(db):
    with TestClient(app) as cliente:
        yield cliente


@pytest.fixture
def admin(cliente, db):
    email = "admin@example.com"
    with db() as sesion:
        registrar_usuario(sesion, email, CLAVE, Rol.ADMIN)
    respuesta = cliente.post("/auth/login", json={"email": email, "password": CLAVE})
    assert respuesta.status_code == 200
    cliente.headers["Authorization"] = f"Bearer {respuesta.json()['access_token']}"
    return cliente


@pytest.fixture
def tokens():
    return TokensJWT(jwt_secret())
