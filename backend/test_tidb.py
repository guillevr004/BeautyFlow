"""Comprueba la configuración sin abrir conexiones a ninguna base externa."""
import secrets
import ssl

import pytest
from sqlalchemy.schema import CreateTable
from sqlalchemy.dialects import mysql

import config
from models import Base


@pytest.fixture
def starter(monkeypatch):
    monkeypatch.setattr(config, "mode", "production")
    monkeypatch.setattr(config, "public", True)
    values = dict(DB_HOST="unit-test.us-east-1.prod.aws.tidbcloud.com",
                  DB_PORT="4000", DB_USER="Test01.beautyflow_app",
                  DB_NAME="beautyflow", DB_PASSWORD=secrets.token_urlsafe(32))
    for key, value in values.items():
        monkeypatch.setenv(key, value)
    return values


def test_tls(starter):
    engine = config.database()
    args, kwargs = engine.dialect.create_connect_args(engine.url)
    assert kwargs["host"] == starter["DB_HOST"]
    assert engine.url.database == "beautyflow"
    assert engine.url.username == starter["DB_USER"]
    assert engine.url.password not in str(engine.url)
    assert engine.pool.checkedout() == 0


def test_driver_options(starter, monkeypatch):
    monkeypatch.setattr(config, "create_engine", lambda url, **options: options)
    options = config.database()["connect_args"]
    ctx = options["ssl"]
    assert ctx.check_hostname and ctx.verify_mode == ssl.CERT_REQUIRED
    assert ctx.minimum_version >= ssl.TLSVersion.TLSv1_2
    assert ctx.cert_store_stats()["x509_ca"] > 0
    assert "pessimistic" in options["init_command"]


@pytest.mark.parametrize("key,value", [
    ("DB_HOST","localhost"), ("DB_HOST","bad.tidbcloud.com.example"),
    ("DB_PORT","33081"), ("DB_NAME","mysql"),
    ("DB_USER","Test01.root"), ("DB_USER","beautyflow_app"),
    ("DB_PASSWORD","")
])
def test_rejects_invalid_configuration(starter, monkeypatch, key, value):
    monkeypatch.setenv(key,value)
    with pytest.raises(RuntimeError):
        config.database()


def test_mysql_ddl():
    ddl = "\n".join(str(CreateTable(table).compile(dialect=mysql.dialect()))
                    for table in Base.metadata.sorted_tables)
    assert ddl.count("FOREIGN KEY") == 3
    assert "UNIQUE (cita)" in ddl
