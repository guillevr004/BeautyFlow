"""Ensaya el arranque público con base temporal y sin credenciales externas."""
import os
import subprocess
import sys
from pathlib import Path

def test_public_startup():
    sandbox = """
import secrets, os
os.environ["DEMO_WRITE_KEY"] = secrets.token_urlsafe(32)
import config
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool
from fastapi.testclient import TestClient
config.database = lambda: create_engine("sqlite://", poolclass=StaticPool,
                                        connect_args={"check_same_thread":False})
from main import app
for _ in range(2):
    with TestClient(app) as client:
        assert client.get("/health").is_success
        assert client.get("/docs").status_code == 404
        assert client.get("/openapi.json").status_code == 404
        assert client.post("/api/pagos",json={}).status_code == 403
        assert len(client.get("/api/resumen").json()["clientes"]) == 12
"""
    subprocess.run([sys.executable,"-B","-c",sandbox],cwd=Path(__file__).parent,
                   env={**os.environ,"APP_ENV":"production","RENDER":"true",
                        "CORS_ORIGINS":"https://salon.netlify.app","SEED_DEMO":"true"},
                   check=True,timeout=30)
