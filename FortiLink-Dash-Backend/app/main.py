from __future__ import annotations

import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import load_env
from app.routers.fortigate import router as fortigate_router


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


app.include_router(fortigate_router, prefix="/api/fortigate")


@app.get("/")
def root() -> dict[str, str]:
    return {"service": "fortilink-dash-backend", "docs": "/docs"}
