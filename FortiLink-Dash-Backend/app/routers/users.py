from __future__ import annotations

import csv
import io
from typing import Annotated, Any

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from pydantic import BaseModel, Field

from app.auth import require_permission
from app.db import db_connection, get_db_config

router = APIRouter(tags=["users"])
_network = require_permission("network_users:manage")

_USER_SELECT = """
    SELECT ID, Username, Password, Departamento, Cargo, COALESCE(is_active, 1) AS is_active
    FROM users
"""


class UserCreateBody(BaseModel):
    username: str = Field(min_length=3, max_length=120)
    password: str = Field(min_length=1, max_length=255)
    departamento: str | None = Field(default=None, max_length=120)
    cargo: str | None = Field(default=None, max_length=120)
    is_active: bool = True


class UserUpdateBody(BaseModel):
    username: str | None = Field(default=None, min_length=3, max_length=120)
    password: str | None = Field(default=None, min_length=1, max_length=255)
    departamento: str | None = Field(default=None, max_length=120)
    cargo: str | None = Field(default=None, max_length=120)
    is_active: bool | None = None


def _normalized(value: str | None) -> str:
    return (value or "").strip()


def _db_required():
    cfg = get_db_config()
    if not cfg:
        raise HTTPException(
            503,
            "Configuración DB incompleta. Defina DB_HOST, DB_PORT, DB_USER, DB_PASSWORD, DB_NAME en backend .env.local",
        )
    return cfg


def _db_schema_hint(exc: Exception) -> HTTPException | None:
    msg = str(exc)
    if "is_active" in msg and ("Unknown column" in msg or "1054" in msg):
        return HTTPException(
            503,
            "Falta columna users.is_active. Ejecute scripts/migrate_users_is_active.py en el servidor backend",
        )
    return None


def _serialize_user(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "ID": int(row["ID"]),
        "Username": str(row["Username"]),
        "Password": str(row["Password"]),
        "Departamento": row.get("Departamento"),
        "Cargo": row.get("Cargo"),
        "isActive": bool(row.get("is_active", 1)),
    }


@router.get("/users")
def list_users(
    username: str = Query(default="", max_length=120),
    _user: Annotated[dict[str, Any], Depends(_network)] = ...,
) -> dict[str, Any]:
    cfg = _db_required()
    q = _normalized(username)
    try:
        with db_connection(cfg) as conn:
            with conn.cursor() as cur:
                if q:
                    cur.execute(
                        f"""
                        {_USER_SELECT}
                        WHERE Username LIKE %s
                        ORDER BY ID ASC
                        """,
                        (f"%{q}%",),
                    )
                else:
                    cur.execute(f"{_USER_SELECT} ORDER BY ID ASC")
                rows = cur.fetchall()
    except Exception as exc:
        hint = _db_schema_hint(exc)
        if hint:
            raise hint from exc
        raise HTTPException(500, str(exc)) from exc
    return {"users": [_serialize_user(r) for r in rows]}


@router.post("/users")
def create_user(
    body: UserCreateBody,
    _user: Annotated[dict[str, Any], Depends(_network)] = ...,
) -> dict[str, Any]:
    cfg = _db_required()
    username = _normalized(body.username)
    if not username:
        raise HTTPException(400, "Username es obligatorio")
    try:
        with db_connection(cfg) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO users (`Username`, `Password`, `Departamento`, `Cargo`, is_active)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (
                        username,
                        _normalized(body.password),
                        _normalized(body.departamento) or None,
                        _normalized(body.cargo) or None,
                        1 if body.is_active else 0,
                    ),
                )
                new_id = cur.lastrowid
            conn.commit()
    except Exception as exc:
        hint = _db_schema_hint(exc)
        if hint:
            raise hint from exc
        msg = str(exc)
        if "Duplicate entry" in msg:
            raise HTTPException(409, "Username ya existe") from exc
        raise HTTPException(500, msg) from exc
    return {"ok": True, "id": new_id}


@router.put("/users/{user_id}")
def update_user(
    user_id: int,
    body: UserUpdateBody,
    _user: Annotated[dict[str, Any], Depends(_network)] = ...,
) -> dict[str, Any]:
    cfg = _db_required()
    fields: list[str] = []
    params: list[Any] = []
    if body.username is not None:
        username = _normalized(body.username)
        if not username:
            raise HTTPException(400, "Username no puede estar vacío")
        fields.append("`Username`=%s")
        params.append(username)
    if body.password is not None:
        password = _normalized(body.password)
        if not password:
            raise HTTPException(400, "Password no puede estar vacío")
        fields.append("`Password`=%s")
        params.append(password)
    if body.departamento is not None:
        fields.append("`Departamento`=%s")
        params.append(_normalized(body.departamento) or None)
    if body.cargo is not None:
        fields.append("`Cargo`=%s")
        params.append(_normalized(body.cargo) or None)
    if body.is_active is not None:
        fields.append("is_active=%s")
        params.append(1 if body.is_active else 0)
    if not fields:
        raise HTTPException(400, "No hay campos para actualizar")

    affected = 0
    try:
        with db_connection(cfg) as conn:
            with conn.cursor() as cur:
                params.append(user_id)
                cur.execute(f"UPDATE users SET {', '.join(fields)} WHERE ID=%s", tuple(params))
                affected = cur.rowcount
            conn.commit()
    except Exception as exc:
        hint = _db_schema_hint(exc)
        if hint:
            raise hint from exc
        msg = str(exc)
        if "Duplicate entry" in msg:
            raise HTTPException(409, "Username ya existe") from exc
        raise HTTPException(500, msg) from exc
    if affected == 0:
        raise HTTPException(404, "Usuario no encontrado")
    return {"ok": True}


@router.delete("/users/{user_id}")
def delete_user(
    user_id: int,
    _user: Annotated[dict[str, Any], Depends(_network)] = ...,
) -> dict[str, Any]:
    cfg = _db_required()
    with db_connection(cfg) as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM users WHERE ID=%s", (user_id,))
            affected = cur.rowcount
        conn.commit()
    if affected == 0:
        raise HTTPException(404, "Usuario no encontrado")
    return {"ok": True}


@router.post("/users/import-csv")
async def import_users_csv(
    file: UploadFile = File(...),
    _user: Annotated[dict[str, Any], Depends(_network)] = ...,
) -> dict[str, Any]:
    cfg = _db_required()
    raw = await file.read()
    if not raw:
        raise HTTPException(400, "Archivo CSV vacío")

    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise HTTPException(400, "CSV debe estar codificado en UTF-8") from exc

    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise HTTPException(400, "CSV inválido: sin cabecera")

    headers = {h.strip().lower(): h for h in reader.fieldnames if h}
    required = ["username", "password"]
    missing = [h for h in required if h not in headers]
    if missing:
        raise HTTPException(400, f"CSV inválido: faltan columnas {', '.join(missing)}")

    has_active_col = "is_active" in headers or "activo" in headers
    active_key = headers.get("is_active") or headers.get("activo")

    inserted = 0
    updated = 0
    errors: list[str] = []
    insert_sql = """
        INSERT INTO users (`Username`, `Password`, `Departamento`, `Cargo`, is_active)
        VALUES (%s, %s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE
          `Password`=VALUES(`Password`),
          `Departamento`=VALUES(`Departamento`),
          `Cargo`=VALUES(`Cargo`),
          is_active=VALUES(is_active)
    """
    insert_sql_legacy = """
        INSERT INTO users (`Username`, `Password`, `Departamento`, `Cargo`)
        VALUES (%s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE
          `Password`=VALUES(`Password`),
          `Departamento`=VALUES(`Departamento`),
          `Cargo`=VALUES(`Cargo`)
    """
    try:
        with db_connection(cfg) as conn:
            with conn.cursor() as cur:
                for idx, row in enumerate(reader, start=2):
                    username = _normalized(row.get(headers["username"]))
                    password = _normalized(row.get(headers["password"]))
                    departamento = _normalized(row.get(headers.get("departamento", ""))) or None
                    cargo = _normalized(row.get(headers.get("cargo", ""))) or None
                    if not username or not password:
                        errors.append(f"Línea {idx}: username/password vacíos")
                        continue
                    is_active = 1
                    if has_active_col and active_key:
                        raw_active = _normalized(row.get(active_key)).lower()
                        if raw_active in ("0", "false", "no", "inactivo", "inactive"):
                            is_active = 0
                    try:
                        if has_active_col:
                            cur.execute(
                                insert_sql,
                                (username, password, departamento, cargo, is_active),
                            )
                        else:
                            cur.execute(
                                insert_sql_legacy,
                                (username, password, departamento, cargo),
                            )
                        if cur.rowcount == 1:
                            inserted += 1
                        else:
                            updated += 1
                    except Exception as exc:
                        errors.append(f"Línea {idx}: {exc}")
                if errors:
                    conn.rollback()
                else:
                    conn.commit()
    except Exception as exc:
        hint = _db_schema_hint(exc)
        if hint:
            raise hint from exc
        raise HTTPException(500, str(exc)) from exc
    if errors:
        raise HTTPException(400, {"error": "Errores en CSV", "details": errors[:20]})
    return {"ok": True, "inserted": inserted, "updated": updated}
