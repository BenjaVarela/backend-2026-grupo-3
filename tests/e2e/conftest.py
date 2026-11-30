import os
import subprocess
import sys
from time import monotonic, sleep
from uuid import uuid4

import httpx2 as httpx
import pytest

from app.domain.auth import Rol
from app.services.auth_service import registrar_usuario
from tests.conftest import ROOT, TEST_SECRET

CLAVE = "clave inicial de prueba 123"


@pytest.fixture(scope="session")
def api_url(postgres_url, tmp_path_factory):
    directorio = tmp_path_factory.mktemp("api")
    puerto = directorio / "puerto"
    log = directorio / "uvicorn.log"
    env = os.environ | {
        "DATABASE_URL": postgres_url.render_as_string(hide_password=False),
        "JWT_SECRET": TEST_SECRET,
        "COOKIE_SECURE": "false",
        "SMTP_HOST": "127.0.0.1",
        "SMTP_PORT": os.getenv("TEST_SMTP_PORT", "11025"),
        "SMTP_TLS": "none",
        "SMTP_USERNAME": "",
        "SMTP_PASSWORD": "",
        "SMTP_FROM": "cafeteria@example.com",
    }
    with log.open("wb") as salida:
        proceso = subprocess.Popen(
            [sys.executable, "-m", "tests.e2e.servidor", str(puerto)],
            cwd=ROOT,
            env=env,
            stdin=subprocess.PIPE,
            stdout=salida,
            stderr=subprocess.STDOUT,
        )
        try:
            with httpx.Client(timeout=1, trust_env=False) as http:
                limite = monotonic() + 20
                while proceso.poll() is None and monotonic() < limite:
                    puerto_publicado = puerto.read_text(encoding="utf-8") if puerto.exists() else ""
                    if puerto_publicado:
                        url = f"http://127.0.0.1:{puerto_publicado}"
                        try:
                            if http.get(f"{url}/health").status_code == 200:
                                break
                        except httpx.TransportError:
                            pass
                    sleep(0.1)
                else:
                    pytest.fail(f"La API de prueba no inició:\n{log.read_text(encoding='utf-8', errors='replace')}")
            yield url
        finally:
            try:
                proceso.communicate(input=b"\n", timeout=15)
            except subprocess.TimeoutExpired:
                proceso.kill()
                proceso.communicate()
                pytest.fail("La API de prueba no se detuvo correctamente.")


@pytest.fixture
def api(api_url):
    with httpx.Client(base_url=api_url, timeout=5, trust_env=False) as cliente:
        yield cliente


@pytest.fixture
def mailpit():
    url = f"http://127.0.0.1:{os.getenv('TEST_MAILPIT_PORT', '18025')}"
    with httpx.Client(base_url=url, timeout=3, trust_env=False) as cliente:
        assert cliente.get("/readyz").status_code == 200
        yield cliente


@pytest.fixture
def cuenta(api):
    email = f"usuario-{uuid4().hex}@example.com"
    respuesta = api.post("/auth/registro", json={"email": email, "password": CLAVE})
    assert respuesta.status_code == 201
    return email


@pytest.fixture
def cuenta_admin(sesiones):
    email = f"admin-{uuid4().hex}@example.com"
    with sesiones() as db:
        registrar_usuario(db, email, CLAVE, Rol.ADMIN)
    return email
