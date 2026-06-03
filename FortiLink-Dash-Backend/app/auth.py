from __future__ import annotations

import json
import os
from datetime import datetime, timedelta, timezone
from typing import Annotated, Any

import bcrypt
import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.config import load_env
from app.db import db_connection, get_db_config
from app.permissions import effective_permissions, has_permission, parse_permissions_json

_bearer = HTTPBearer(auto_error=False)

JWT_ALGORITHM = "HS256"
JWT_EXPIRE_HOURS = 12

_USER_SELECT = """
    SELECT id, username, full_name, email, role, is_active, permissions_json
    FROM dashboard_users
"""


def _jwt_secret() -> str:
    load_env()
    secret = (os.getenv("JWT_SECRET") or "").strip()
    if not secret:
        secret = (os.getenv("FORTIGATE_API_KEY") or "fortilink-dash-dev-secret-change-me").strip()
    return secret


def hash_password(plain: str) -> str:
    return bcrypt.hashpw(plain.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(plain: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))
    except ValueError:
        return False


def create_access_token(user_id: int, username: str, role: str) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "username": username,
        "role": role,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(hours=JWT_EXPIRE_HOURS)).timestamp()),
    }
    return jwt.encode(payload, _jwt_secret(), algorithm=JWT_ALGORITHM)


def decode_access_token(token: str) -> dict[str, Any]:
    try:
        return jwt.decode(token, _jwt_secret(), algorithms=[JWT_ALGORITHM])
    except jwt.PyJWTError as exc:
        raise HTTPException(401, "Sesion invalida o expirada") from exc


def _row_to_user(row: dict[str, Any]) -> dict[str, Any]:
    role = str(row["role"])
    custom = parse_permissions_json(row.get("permissions_json"))
    perms = sorted(effective_permissions(role, custom))
    return {
        "id": int(row["id"]),
        "username": str(row["username"]),
        "fullName": row.get("full_name") or "",
        "email": row.get("email") or "",
        "role": role,
        "isActive": bool(row.get("is_active", 1)),
        "permissions": perms,
        "useCustomPermissions": custom is not None,
    }


def user_has_permission(user: dict[str, Any], permission: str) -> bool:
    custom = None
    if user.get("useCustomPermissions"):
        custom = list(user.get("permissions") or [])
    elif "permissions_json" in user:
        custom = parse_permissions_json(user.get("permissions_json"))
    return has_permission(user["role"], permission, custom)


def fetch_user_by_id(user_id: int) -> dict[str, Any] | None:
    cfg = get_db_config()
    if not cfg:
        return None
    with db_connection(cfg) as conn:
        with conn.cursor() as cur:
            cur.execute(
                f"{_USER_SELECT} WHERE id = %s AND is_active = 1",
                (user_id,),
            )
            row = cur.fetchone()
    return _row_to_user(row) if row else None


def authenticate_user(username: str, password: str) -> dict[str, Any] | None:
    cfg = get_db_config()
    if not cfg:
        return None
    name = username.strip()
    if not name:
        return None
    with db_connection(cfg) as conn:
        with conn.cursor() as cur:
            cur.execute(
                f"""
                SELECT id, username, password_hash, full_name, email, role, is_active, permissions_json
                FROM dashboard_users
                WHERE username = %s
                LIMIT 1
                """,
                (name,),
            )
            row = cur.fetchone()
            if not row or not row.get("is_active"):
                return None
            if not verify_password(password, str(row["password_hash"])):
                return None
            cur.execute(
                "UPDATE dashboard_users SET last_login_at = NOW() WHERE id = %s",
                (row["id"],),
            )
        conn.commit()
    return _row_to_user(row)


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> dict[str, Any]:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(401, "Autenticacion requerida")
    payload = decode_access_token(credentials.credentials)
    user_id = int(payload.get("sub") or 0)
    user = fetch_user_by_id(user_id)
    if not user:
        raise HTTPException(401, "Usuario no encontrado o inactivo")
    if user["role"] != payload.get("role"):
        raise HTTPException(401, "Token invalido")
    return user


def require_permission(permission: str):
    async def _dep(user: Annotated[dict[str, Any], Depends(get_current_user)]) -> dict[str, Any]:
        if not user_has_permission(user, permission):
            raise HTTPException(403, "No tiene permisos para esta accion")
        return user

    return _dep


def require_any_permission(*permissions: str):
    """Al menos uno de los permisos (p. ej. soc:view o dashboard:view legacy)."""

    async def _dep(user: Annotated[dict[str, Any], Depends(get_current_user)]) -> dict[str, Any]:
        if not any(user_has_permission(user, p) for p in permissions):
            raise HTTPException(403, "No tiene permisos para esta accion")
        return user

    return _dep


def permissions_json_for_db(perms: list[str] | None) -> str | None:
    if perms is None:
        return None
    return json.dumps(perms)
