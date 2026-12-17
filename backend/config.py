import certifi
import os
import re
import ssl
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import URL, create_engine
from sqlalchemy.pool import StaticPool

mode = os.getenv("APP_ENV", "local")
if mode not in {"local", "production", "test"} or (os.getenv("RENDER") and mode != "production"):
    raise RuntimeError("Revisa APP_ENV antes de iniciar.")
public = mode == "production"
if mode == "local":
    load_dotenv(Path(__file__).resolve().parents[1] / ".env")
    if os.getenv("APP_ENV", "local") != "local":
        raise RuntimeError("Usa un archivo .env exclusivamente local.")

def required(key):
    value = os.getenv(key)
    if not value:
        raise RuntimeError(f"Falta {key}.")
    return value

def allowed_origins(raw):
    origins = [x.strip() for x in raw.split(",")]
    if not all(re.fullmatch(r"https://[a-zA-Z0-9-]+(?:\.[a-zA-Z0-9-]+)+", x) for x in origins):
        raise RuntimeError("CORS_ORIGINS requiere orígenes HTTPS exactos sin ruta.")
    return origins

origins = allowed_origins(required("CORS_ORIGINS")) if public else []
write_key = os.getenv("DEMO_WRITE_KEY", "") if public else ""
if write_key and not re.fullmatch(r"[A-Za-z0-9_-]{32,128}", write_key):
    raise RuntimeError("DEMO_WRITE_KEY debe ser un secreto aleatorio de 32 a 128 caracteres.")

def database():
    if mode == "test":
        return create_engine("sqlite://", poolclass=StaticPool,
                             connect_args={"check_same_thread": False})
    opts = {"connect_timeout": 10, "read_timeout": 20, "write_timeout": 20}
    if public:
        host, user = required("DB_HOST"), required("DB_USER")
        port, name = int(required("DB_PORT")), required("DB_NAME")
        if not re.fullmatch(r"(?:[a-z0-9-]+\.)+tidbcloud\.com", host) or port != 4000:
            raise RuntimeError("Usa el nombre DNS público de TiDB Cloud y el puerto 4000.")
        if not re.fullmatch(r"[A-Za-z0-9_-]+\.beautyflow_app", user) or name != "beautyflow":
            raise RuntimeError("Usa el usuario con prefijo de TiDB y la base beautyflow.")
        ctx = ssl.create_default_context(cafile=certifi.where())
        ctx.minimum_version = ssl.TLSVersion.TLSv1_2
        ctx.verify_mode = ssl.CERT_REQUIRED
        ctx.check_hostname = True
        opts["ssl"] = ctx
        opts["init_command"] = "SET SESSION tidb_txn_mode = 'pessimistic'"
    else:
        host, user = "127.0.0.1", required("DB_USER")
        port, name = int(os.getenv("DB_PORT", "3306")), "beautyflow"
    url = URL.create("mysql+pymysql", username=user, password=required("DB_PASSWORD"),
                     host=host, port=port, database=name)
    return create_engine(url, connect_args=opts, pool_pre_ping=True, pool_recycle=240,
                         pool_size=3, max_overflow=2, pool_timeout=8, hide_parameters=True)
