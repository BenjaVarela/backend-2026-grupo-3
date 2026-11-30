import os
from pathlib import Path
from uuid import uuid4

import pytest
from alembic.config import Config
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker

from alembic import command

ROOT = Path(__file__).resolve().parents[1]
TEST_SECRET = "local-test-key-only-" + "x" * 32

# Los módulos pueden importar app.database sin conectarse a PostgreSQL durante las unitarias.
os.environ["DATABASE_URL"] = "postgresql+psycopg2://qa:qa@127.0.0.1:55432/unit_test"
os.environ["JWT_SECRET"] = TEST_SECRET
os.environ["COOKIE_SECURE"] = "false"
os.environ["APP_ORIGINS"] = "http://127.0.0.1:8000"


@pytest.fixture(scope="session")
def postgres_url():
    maintenance_url = make_url(os.getenv("TEST_POSTGRES_URL", "postgresql+psycopg2://qa:qa@127.0.0.1:55432/postgres"))
    if (
        maintenance_url.get_backend_name() != "postgresql"
        or maintenance_url.host not in {"127.0.0.1", "localhost", "::1"}
        or maintenance_url.database != "postgres"
        or maintenance_url.query
    ):
        pytest.fail("TEST_POSTGRES_URL debe apuntar a la base de mantenimiento postgres de una instancia local.")

    name = f"cafeteria_test_{uuid4().hex}"
    url = maintenance_url.set(database=name)
    engine = create_engine(maintenance_url, isolation_level="AUTOCOMMIT", connect_args={"connect_timeout": 5})
    try:
        with engine.connect() as conn:
            conn.execute(text(f'CREATE DATABASE "{name}"'))
        try:
            config = Config(str(ROOT / "alembic.ini"))
            config.set_main_option("script_location", str(ROOT / "alembic"))
            with pytest.MonkeyPatch.context() as env:
                env.setenv("DATABASE_URL", url.render_as_string(hide_password=False))
                command.upgrade(config, "head")
            yield url
        finally:
            with engine.connect() as conn:
                conn.execute(text(f'DROP DATABASE "{name}" WITH (FORCE)'))
    finally:
        engine.dispose()


@pytest.fixture(scope="session")
def sesiones(postgres_url):
    engine = create_engine(postgres_url, pool_pre_ping=True, hide_parameters=True)
    try:
        yield sessionmaker(bind=engine, autoflush=False)
    finally:
        engine.dispose()
