import re
from time import monotonic, sleep
from uuid import uuid4

import httpx2 as httpx
import pytest

from tests.e2e.conftest import CLAVE

CSRF = {"X-CSRF-Protection": "1"}
COOKIE = "refresh_token"
NUEVA_CLAVE = "clave nueva de prueba 456"


def login(api, email, clave=CLAVE):
    return api.post("/auth/login", json={"email": email, "password": clave})


def bearer(respuesta):
    assert respuesta.status_code == 200
    return {"Authorization": f"Bearer {respuesta.json()['access_token']}"}


def token_del_correo(mailpit, email):
    limite = monotonic() + 10
    while monotonic() < limite:
        mensajes = mailpit.get("/api/v1/messages").raise_for_status().json()["messages"] or []
        for mensaje in mensajes:
            if any(destinatario["Address"] == email for destinatario in mensaje["To"]):
                detalle = mailpit.get(f"/api/v1/message/{mensaje['ID']}").raise_for_status().json()
                lineas = detalle["Text"].splitlines()
                tokens = [linea for linea in lineas if re.fullmatch(r"[\w-]+\.[\w-]+\.[\w-]+", linea)]
                assert len(tokens) == 1, "El correo debe contener un JWT de recuperación."
                return tokens[0]
        sleep(0.1)
    pytest.fail("Mailpit no recibió el correo de recuperación para la cuenta de prueba.")


def test_sesion_crea_y_consulta_categoria_y_cierra_sesion(api, cuenta_admin):
    sin_bearer = api.get("/productos/")
    assert sin_bearer.status_code == 401
    assert sin_bearer.headers["WWW-Authenticate"] == "Bearer"
    assert login(api, cuenta_admin, "incorrecta").status_code == 401

    sesion = login(api, cuenta_admin)
    acceso = bearer(sesion)
    datos = {"nombre": f"Sesión {uuid4().hex}"}
    creada = api.post("/categorias/", json=datos, headers=acceso)
    assert creada.status_code == 201
    categoria = creada.json()
    consulta = api.get(f"/categorias/{categoria['id']}", headers=acceso)
    assert consulta.status_code == 200
    assert consulta.json() == categoria
    assert categoria["nombre"] == datos["nombre"]
    cookie = sesion.headers["set-cookie"].lower()
    assert all(atributo in cookie for atributo in ("httponly", "samesite=lax", "path=/auth"))
    assert api.post("/auth/refresh").status_code == 403
    assert api.post("/auth/refresh", headers=CSRF | {"Origin": "http://otro.example.com"}).status_code == 403

    anterior = api.cookies.get(COOKIE)
    renovada = api.post("/auth/refresh", headers=CSRF)
    assert api.get("/auth/me", headers=bearer(renovada)).json()["email"] == cuenta_admin
    refresh = api.cookies.get(COOKIE)
    assert refresh and refresh != anterior
    assert api.post("/auth/logout", headers=CSRF).status_code == 204
    assert api.cookies.get(COOKIE) is None
    assert api.post("/auth/refresh", headers=CSRF | {"Cookie": f"{COOKIE}={refresh}"}).status_code == 401


def test_recuperacion_por_mailpit_cambia_clave_e_invalida_credenciales(api, cuenta, mailpit):
    sesion = login(api, cuenta)
    anterior = bearer(sesion)
    refresh = api.cookies.get(COOKIE)
    assert refresh

    respuesta = api.post("/auth/recuperacion", json={"email": cuenta})
    desconocida = api.post("/auth/recuperacion", json={"email": f"ausente-{uuid4().hex}@example.com"})
    assert respuesta.status_code == desconocida.status_code == 202
    assert respuesta.json() == desconocida.json()
    token = token_del_correo(mailpit, cuenta)

    datos = {"token": token, "nueva_password": NUEVA_CLAVE}
    assert api.post("/auth/restablecer", json=datos | {"token": "invalido"}).status_code == 400
    assert api.post("/auth/restablecer", json=datos).status_code == 204
    assert api.get("/auth/me", headers=anterior).status_code == 401
    assert api.post("/auth/refresh", headers=CSRF | {"Cookie": f"{COOKIE}={refresh}"}).status_code == 401
    assert login(api, cuenta, CLAVE).status_code == 401
    assert api.post("/auth/restablecer", json=datos).status_code == 400
    nueva = login(api, cuenta, NUEVA_CLAVE)
    assert api.get("/auth/me", headers=bearer(nueva)).json()["email"] == cuenta


def test_usuario_y_admin_tienen_permisos_distintos_en_la_misma_accion(api, cuenta, cuenta_admin):
    datos = {"nombre": f"Demo {uuid4().hex}"}
    assert api.post("/categorias/", json=datos).status_code == 401
    usuario = bearer(login(api, cuenta))
    assert api.get("/categorias/", headers=usuario).status_code == 200
    assert api.post("/categorias/", json=datos, headers=usuario).status_code == 403

    with httpx.Client(base_url=api.base_url, trust_env=False) as admin:
        acceso_admin = bearer(login(admin, cuenta_admin))
        creada = admin.post("/categorias/", json=datos, headers=acceso_admin)
        assert creada.status_code == 201

    consulta = api.get(f"/categorias/{creada.json()['id']}", headers=usuario)
    assert consulta.status_code == 200
    assert consulta.json()["nombre"] == datos["nombre"]
