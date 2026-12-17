"""Arranque de desarrollo para la instalación local de BeautyFlow."""
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
from urllib.request import urlopen
from dotenv import dotenv_values

if os.getenv("RENDER") or os.getenv("APP_ENV", "local") != "local":
    raise SystemExit("iniciar.py es exclusivamente local.")
root = Path(__file__).resolve().parent
settings = dotenv_values(root / ".env")
if settings.get("APP_ENV", "local") != "local":
    raise SystemExit("Usa un .env local.")
for name in ("DB_USER", "DB_PASSWORD", "DB_PORT"):
    os.environ[name] = settings[name]
port = int(settings["DB_PORT"])

def listening(number):
    with socket.socket() as sock:
        sock.settimeout(.3)
        return sock.connect_ex(("127.0.0.1", number)) == 0

def start(number, command, folder):
    if listening(number):
        print(f"Puerto {number} en uso. Se omite el arranque de este proceso.")
        return
    proc = subprocess.Popen(command, cwd=folder)
    for _ in range(90):
        if proc.poll() is not None:
            raise SystemExit(f"Error al iniciar el servicio del puerto {number}.")
        if listening(number):
            return
        time.sleep(.5)
    raise SystemExit(f"El puerto {number} sigue sin responder.")

if port == 33081 and (root / ".mysql/data/mysql.ibd").exists():
    start(port, [r"C:\Program Files\MySQL\MySQL Server 8.0\bin\mysqld.exe",
        "--no-defaults", f"--datadir={root / '.mysql/data'}", "--port=33081",
        "--bind-address=127.0.0.1", "--mysqlx=OFF", "--console"], root)
start(8001, [sys.executable, "-m", "uvicorn", "main:app", "--port", "8001"], root / "backend")
start(5173, ["node", "node_modules/vite/bin/vite.js"], root / "frontend")
url = "http://127.0.0.1:5173"
with urlopen(url + "/api/resumen", timeout=10) as response:
    import json
    assert "citas" in json.load(response)
print(f"BeautyFlow disponible en {url}. Mantén abierta esta terminal.")

