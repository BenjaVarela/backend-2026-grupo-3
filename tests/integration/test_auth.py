from time import time

import pytest
from sqlalchemy import select

from app import crear_admin
from app.domain.auth import LOGIN_BLOCK_TTL, LOGIN_MAX_ATTEMPTS, CredencialInvalida, Rol
from app.infrastructure.auth_models import RefreshToken, Usuario
from app.infrastructure.security import hash_refresh, verificar_password
from app.services import auth_service
from app.services.auth_service import AuthServicio, registrar_usuario
from tests.integration.conftest import CLAVE

EMAIL = "prueba@example.com"
NUEVA_CLAVE = "otra clave de prueba 123"


def test_registro_normaliza_email_y_mantiene_una_sola_cuenta(cliente, db):
    respuesta = cliente.post("/auth/registro", json={"email": "Prueba@EXAMPLE.COM", "password": CLAVE})
    assert respuesta.status_code == 201
    usuario_id = respuesta.json()["id"]
    assert respuesta.json() == {"id": usuario_id, "email": EMAIL, "rol": "usuario"}
    assert cliente.post("/auth/registro", json={"email": EMAIL, "password": CLAVE}).status_code == 409
    with db() as sesion:
        usuarios = sesion.scalars(select(Usuario)).all()
        assert [usuario.id for usuario in usuarios] == [usuario_id]
        assert usuarios[0].password_hash != CLAVE
        assert verificar_password(CLAVE, usuarios[0].password_hash)


def test_login_bloquea_temporalmente_y_reinicia_contador(cliente, db, monkeypatch):
    ahora = int(time())
    monkeypatch.setattr(auth_service, "time", lambda: ahora)
    with db() as sesion:
        usuario_id = registrar_usuario(sesion, EMAIL, CLAVE).id

    for intento in range(1, LOGIN_MAX_ATTEMPTS + 1):
        assert cliente.post("/auth/login", json={"email": EMAIL, "password": "incorrecta"}).status_code == 401
        with db() as sesion:
            usuario = sesion.get(Usuario, usuario_id)
            assert usuario.intentos_fallidos == intento % LOGIN_MAX_ATTEMPTS
            assert usuario.bloqueo_hasta == (ahora + LOGIN_BLOCK_TTL if intento == LOGIN_MAX_ATTEMPTS else 0)

    assert cliente.post("/auth/login", json={"email": EMAIL, "password": CLAVE}).status_code == 401
    ahora += LOGIN_BLOCK_TTL
    assert cliente.post("/auth/login", json={"email": EMAIL, "password": CLAVE}).status_code == 200
    with db() as sesion:
        usuario = sesion.get(Usuario, usuario_id)
        assert (usuario.intentos_fallidos, usuario.bloqueo_hasta) == (0, 0)


def test_rotacion_persiste_y_reutilizar_refresh_revoca_la_familia(db, tokens):
    with db() as sesion:
        usuario_id = registrar_usuario(sesion, EMAIL, CLAVE).id
        emitida = AuthServicio(sesion, tokens).login(EMAIL, CLAVE)

    anterior = hash_refresh(emitida.refresh_token)
    with db() as sesion:
        fila = sesion.get(RefreshToken, anterior)
        assert (fila.usuario_id, fila.expira) == (usuario_id, emitida.refresh_expira)
        assert not fila.rotado and not fila.revocado
        assert sesion.get(RefreshToken, emitida.refresh_token) is None
        renovada = AuthServicio(sesion, tokens).renovar(emitida.refresh_token)

    actual = hash_refresh(renovada.refresh_token)
    with db() as sesion:
        vieja = sesion.get(RefreshToken, anterior)
        nueva = sesion.get(RefreshToken, actual)
        assert anterior != actual
        assert vieja.rotado and not nueva.rotado
        assert vieja.familia == nueva.familia and vieja.expira == nueva.expira
        with pytest.raises(CredencialInvalida):
            AuthServicio(sesion, tokens).renovar(emitida.refresh_token)

    with db() as sesion:
        assert sesion.get(RefreshToken, anterior).revocado
        assert sesion.get(RefreshToken, actual).revocado
        with pytest.raises(CredencialInvalida):
            AuthServicio(sesion, tokens).renovar(renovada.refresh_token)


def test_consumir_recuperacion_persiste_hash_nuevo_e_invalida_sesiones(db, tokens):
    with db() as sesion:
        usuario_id = registrar_usuario(sesion, EMAIL, CLAVE).id
        servicio = AuthServicio(sesion, tokens)
        anterior = servicio.login(EMAIL, CLAVE)
        segunda = servicio.login(EMAIL, CLAVE)
        destinatario, token = servicio.preparar_recuperacion(EMAIL)
        assert destinatario == EMAIL
        assert servicio.preparar_recuperacion(EMAIL) is None
        assert servicio.preparar_recuperacion("ausente@example.com") is None

    with db() as sesion:
        usuario = sesion.get(Usuario, usuario_id)
        assert usuario.reset_jti == tokens.validar(token, "password_reset", "jti")["jti"]
        assert usuario.version_acceso == 0
        AuthServicio(sesion, tokens).restablecer(token, NUEVA_CLAVE)

    with db() as sesion:
        usuario = sesion.get(Usuario, usuario_id)
        assert usuario.reset_jti is None and usuario.version_acceso == 1
        assert verificar_password(NUEVA_CLAVE, usuario.password_hash)
        assert not verificar_password(CLAVE, usuario.password_hash)
        assert sesion.get(RefreshToken, hash_refresh(anterior.refresh_token)).revocado
        assert sesion.get(RefreshToken, hash_refresh(segunda.refresh_token)).revocado
        with pytest.raises(CredencialInvalida):
            AuthServicio(sesion, tokens).restablecer(token, "tercera clave de prueba")

    with db() as sesion:
        usuario = sesion.get(Usuario, usuario_id)
        assert usuario.version_acceso == 1
        assert verificar_password(NUEVA_CLAVE, usuario.password_hash)


def test_cli_admin_persiste_rol_y_rechaza_duplicado(db, monkeypatch):
    monkeypatch.setattr(crear_admin, "SessionLocal", db)
    monkeypatch.setattr(crear_admin, "getpass", lambda _: CLAVE)
    monkeypatch.setattr("sys.argv", ["crear_admin", EMAIL])
    crear_admin.main()
    with pytest.raises(SystemExit) as error:
        crear_admin.main()
    assert error.value.code == 2
    with db() as sesion:
        usuarios = sesion.scalars(select(Usuario)).all()
        assert [(usuario.email, usuario.rol) for usuario in usuarios] == [(EMAIL, Rol.ADMIN)]
