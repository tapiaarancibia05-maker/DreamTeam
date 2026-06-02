from __future__ import annotations

from typing import Annotated, Any

import pymysql
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.auth import authenticate_user, create_access_token, get_current_user
from app.db import get_db_config

router = APIRouter(tags=["auth"])


class LoginBody(BaseModel):
    username: str = Field(min_length=2, max_length=120)
    password: str = Field(min_length=1, max_length=255)


@router.post("/login")
def login(body: LoginBody) -> dict[str, Any]:
    cfg = get_db_config()
    if not cfg:
        raise HTTPException(503, "Base de datos no configurada")
    try:
        user = authenticate_user(body.username, body.password)
    except pymysql.err.OperationalError as exc:
        raise HTTPException(
            503,
            "Base de datos no disponible. Encienda MariaDB en 192.168.1.112 (sudo systemctl start mariadb).",
        ) from exc
    if not user:
        raise HTTPException(401, "Usuario o contraseña incorrectos")
    token = create_access_token(user["id"], user["username"], user["role"])
    return {"accessToken": token, "user": user}


@router.get("/me")
def me(user: Annotated[dict[str, Any], Depends(get_current_user)]) -> dict[str, Any]:
    return {"user": user}


@router.get("/permissions")
def my_permissions(user: Annotated[dict[str, Any], Depends(get_current_user)]) -> dict[str, Any]:
    from app.permissions import permission_catalog

    return {
        "role": user["role"],
        "permissions": user.get("permissions") or [],
        "catalog": permission_catalog(),
    }
