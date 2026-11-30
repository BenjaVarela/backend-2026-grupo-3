from datetime import UTC, datetime

import jwt.api_jwt
import pytest
from pydantic import ValidationError

from app.domain.auth import CredencialInvalida, normalizar_email
from app.infrastructure.security import TokensJWT, hash_password, verificar_password
from app.schemas.auth import Registro, Restablecimiento
from tests.conftest import TEST_SECRET


@pytest.fixture
def reloj(monkeypatch):
    class Reloj(datetime):
        instante = datetime(2026, 11, 1, tzinfo=UTC)

        @classmethod
        def now(cls, tz=None):
            return cls.instante.astimezone(tz) if tz else cls.instante.replace(tzinfo=None)

    monkeypatch.setattr(jwt.api_jwt, "datetime", Reloj)
    return Reloj


def test_argon2_valida_credenciales_y_rechaza_clave_incorrecta():
    clave = "clave de prueba 123"
    password_hash = hash_password(clave)
    assert password_hash.startswith("$argon2id$")
    assert verificar_password(clave, password_hash)
    assert not verificar_password("clave incorrecta", password_hash)
    assert not verificar_password(clave, None)


@pytest.mark.parametrize("longitud", [11, 129])
def test_registro_y_restablecimiento_comparten_limites_de_clave(longitud):
    with pytest.raises(ValidationError):
        Registro(email="prueba@example.com", password="p" * longitud)
    with pytest.raises(ValidationError):
        Restablecimiento(token="token", nueva_password="p" * longitud)


def test_email_se_normaliza_y_clave_se_acepta_en_el_limite():
    datos = Registro(email="Prueba@EXAMPLE.COM", password="p" * 12)
    assert normalizar_email(datos.email) == "prueba@example.com"
    assert datos.password.get_secret_value() == "p" * 12


def test_jwt_expira_exactamente_en_exp(reloj):
    tokens = TokensJWT(TEST_SECRET)
    ahora = int(reloj.instante.timestamp())
    token = tokens.emitir(7, "access", ahora + 1, ver=3)
    assert tokens.validar(token, "access", "ver") == {"sub": "7", "exp": ahora + 1, "type": "access", "ver": 3}

    reloj.instante = datetime.fromtimestamp(ahora + 1, tz=UTC)
    with pytest.raises(CredencialInvalida):
        tokens.validar(token, "access", "ver")


def test_jwt_rechaza_firma_alterada_y_otro_proposito(reloj):
    tokens = TokensJWT(TEST_SECRET)
    expira = int(reloj.instante.timestamp()) + 60
    cabecera, payload, firma = tokens.emitir(7, "access", expira, ver=3).split(".")
    firma_alterada = ("A" if firma[0] != "A" else "B") + firma[1:]
    with pytest.raises(CredencialInvalida):
        tokens.validar(f"{cabecera}.{payload}.{firma_alterada}", "access", "ver")

    reset = tokens.emitir(7, "password_reset", expira, jti="permiso", ver=3)
    with pytest.raises(CredencialInvalida):
        tokens.validar(reset, "access", "ver")


@pytest.mark.parametrize("usuario_id", [0, -1, 2_147_483_648])
def test_jwt_rechaza_identificadores_fuera_del_dominio(reloj, usuario_id):
    tokens = TokensJWT(TEST_SECRET)
    token = tokens.emitir(usuario_id, "access", int(reloj.instante.timestamp()) + 60, ver=0)
    with pytest.raises(CredencialInvalida):
        tokens.validar(token, "access", "ver")
