from collections import OrderedDict
from secrets import compare_digest
from time import monotonic
from fastapi.responses import JSONResponse
from starlette.middleware.cors import CORSMiddleware

class Limits:
    def __init__(self):
        self.buckets = OrderedDict()

    def accept(self, key, maximum):
        minute = int(monotonic() // 60)
        last, count = self.buckets.pop(key, (-1, 0))
        count = count + 1 if minute == last else 1
        self.buckets[key] = (minute, count)
        if len(self.buckets) > 4096:
            self.buckets.popitem(last=False)
        return count <= maximum

def protect(app, origins, key):
    limits = Limits()

    @app.middleware("http")
    async def guard(request, call_next):
        ip = request.client.host if request.client else "unknown"
        write = request.method not in {"GET","OPTIONS","HEAD"}
        health = request.url.path == "/health" and request.method == "GET"
        if not limits.accept((ip, write, health), 15 if write else 120):
            return JSONResponse({"detail":"Demasiadas solicitudes. Espera un minuto."},
                                429, headers={"Retry-After":"60"})
        origin = request.headers.get("origin")
        if origin and origin not in origins:
            return JSONResponse({"detail":"Origen no autorizado."}, 403)
        if write:
            token = request.headers.get("authorization", "").encode()
            if not key or not compare_digest(token, ("Bearer " + key).encode()):
                return JSONResponse({"detail":"Se requiere una clave válida de edición."},403)
            if request.headers.get("content-type","").split(";")[0] != "application/json":
                return JSONResponse({"detail":"Se requiere JSON."},415)
            length = request.headers.get("content-length","")
            if not length.isdecimal() or len(length)>5 or int(length)>8192:
                return JSONResponse({"detail":"Tamaño de solicitud no admitido."},413)
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    app.add_middleware(CORSMiddleware, allow_origins=origins,
                       allow_methods=["GET","POST","PUT"],
                       allow_headers=["Authorization","Content-Type"])
