from __future__ import annotations

import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse

from app.config import load_env
from app.routers.auth import router as auth_router
from app.routers.dashboard_users import router as dashboard_users_router
from app.routers.fortigate import router as fortigate_router
from app.routers.users import router as users_router
from app.routers.analytics import router as analytics_router
from app.routers.soc import router as soc_router
from app.routers.cisco import router as cisco_router


@asynccontextmanager
async def lifespan(_app: FastAPI):
    load_env()
    yield


load_env()


def _parse_origins(raw: str | None) -> list[str]:
    if not raw:
        return [
            "http://localhost:9002",
            "http://127.0.0.1:9002",
            "http://localhost:3000",
            "http://127.0.0.1:3000",
        ]
    return [item.strip() for item in raw.split(",") if item.strip()]


app = FastAPI(title="FortiLink Dash API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=_parse_origins(os.getenv("CORS_ALLOWED_ORIGINS")),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(HTTPException)
async def http_exception_handler(_request: Request, exc: HTTPException) -> JSONResponse:
    d = exc.detail
    if isinstance(d, dict):
        return JSONResponse(status_code=exc.status_code, content=d)
    return JSONResponse(status_code=exc.status_code, content={"error": str(d)})


app.include_router(auth_router, prefix="/api/auth")
app.include_router(dashboard_users_router, prefix="/api")
app.include_router(fortigate_router, prefix="/api/fortigate")
app.include_router(users_router, prefix="/api")
app.include_router(analytics_router, prefix="/api")
app.include_router(soc_router, prefix="/api/soc")
app.include_router(cisco_router, prefix="/api/cisco")


@app.get("/")
def root() -> dict[str, str]:
    return {"service": "fortilink-dash-backend", "docs": "/docs"}


@app.get("/conexion-exitosa", response_class=HTMLResponse)
def conexion_exitosa() -> str:
    return """<!doctype html>
<html lang="es">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Conexión exitosa</title>
  <style>
    :root { color-scheme: light; }
    body {
      margin: 0;
      font-family: Arial, Helvetica, sans-serif;
      background: linear-gradient(135deg, #0f172a, #1e3a8a);
      color: #fff;
      min-height: 100vh;
      display: grid;
      place-items: center;
    }
    .card {
      width: min(92vw, 560px);
      background: rgba(255, 255, 255, 0.1);
      border: 1px solid rgba(255, 255, 255, 0.2);
      border-radius: 18px;
      padding: 28px;
      text-align: center;
      backdrop-filter: blur(8px);
      box-shadow: 0 14px 40px rgba(0, 0, 0, 0.3);
    }
    .ok {
      margin: 0 auto 14px;
      width: 70px;
      height: 70px;
      border-radius: 999px;
      display: grid;
      place-items: center;
      background: #22c55e;
      font-size: 40px;
      font-weight: 700;
      color: #052e16;
    }
    h1 { margin: 6px 0 10px; font-size: 30px; }
    p { margin: 0; opacity: 0.95; line-height: 1.4; }
    .hint { margin-top: 12px; font-size: 14px; opacity: 0.85; }
  </style>
</head>
<body>
  <main class="card">
    <div class="ok">✓</div>
    <h1>Conexión exitosa</h1>
    <p>Tu usuario fue autenticado correctamente en el portal cautivo.</p>
    <p class="hint">Ya puedes navegar con normalidad.</p>
  </main>
</body>
</html>
"""
