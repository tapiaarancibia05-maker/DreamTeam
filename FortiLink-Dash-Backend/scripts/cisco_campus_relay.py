#!/usr/bin/env python3
"""
Relay HTTP para Cisco cuando el backend AWS no puede SSH al Forti (CPE bloquea :22).

Ejecutar en un PC del lab con ruta a 192.168.50.10 (o salto Forti local):
  set CISCO_LAN5_HOST=192.168.50.10
  set CISCO_SSH_USER=fortilink
  set CISCO_SSH_PASSWORD=***
  set CISCO_RELAY_API_KEY=clave_secreta_larga
  python scripts/cisco_campus_relay.py

Exponer con ngrok/cloudflared y en EC2:
  CISCO_TRANSPORT=relay
  CISCO_RELAY_URL=https://xxxx.ngrok-free.app
  CISCO_RELAY_API_KEY=clave_secreta_larga
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel

from app.cisco_client import fetch_switch_snapshot, set_interface_description, set_interface_status
from app.cisco_config import get_cisco_config
from app.config import load_env

load_env()
API_KEY = (os.getenv("CISCO_RELAY_API_KEY") or "").strip()
app = FastAPI(title="FortiLink Cisco Campus Relay")


def _auth(x_relay_key: str | None) -> None:
    if not API_KEY or x_relay_key != API_KEY:
        raise HTTPException(status_code=401, detail="Relay API key invalida")


class PortAction(BaseModel):
    up: bool | None = None
    description: str | None = None


@app.get("/health")
def health(x_relay_key: str | None = Header(default=None, alias="X-Relay-Key")) -> dict:
    _auth(x_relay_key)
    cfg = get_cisco_config()
    if not cfg:
        raise HTTPException(status_code=503, detail="Cisco no configurado en relay")
    return {"ok": True, "host": cfg.host}


@app.get("/snapshot")
def snapshot(x_relay_key: str | None = Header(default=None, alias="X-Relay-Key")) -> dict:
    _auth(x_relay_key)
    cfg = get_cisco_config()
    if not cfg:
        raise HTTPException(status_code=503, detail="Cisco no configurado")
    os.environ["CISCO_TRANSPORT"] = "direct"
    return fetch_switch_snapshot(cfg)


@app.put("/interfaces/{port}")
def put_port(
    port: str,
    body: PortAction,
    x_relay_key: str | None = Header(default=None, alias="X-Relay-Key"),
) -> dict:
    _auth(x_relay_key)
    cfg = get_cisco_config()
    if not cfg:
        raise HTTPException(status_code=503, detail="Cisco no configurado")
    if port in cfg.protected_ports:
        raise HTTPException(status_code=403, detail="Puerto protegido")
    os.environ["CISCO_TRANSPORT"] = "direct"
    if body.up is not None:
        set_interface_status(cfg, port, body.up)
    if body.description is not None:
        set_interface_description(cfg, port, body.description)
    return {"ok": True, "port": port}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("CISCO_RELAY_PORT", "8765")))
