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


class UserCreateBody(BaseModel):
    username: str = Field(min_length=3, max_length=120)
    password: str = Field(min_length=1, max_length=255)
    departamento: str | None = Field(default=None, max_length=120)
    cargo: str | None = Field(default=None, max_length=120)


class UserUpdateBody(BaseModel):
    username: str | None = Field(default=None, min_length=3, max_length=120)
    password: str | None = Field(default=None, min_length=1, max_length=255)
    departamento: str | None = Field(default=None, max_length=120)
    cargo: str | None = Field(default=None, max_length=120)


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


@router.get("/users")
def list_users(
    username: str = Query(default="", max_length=120),
    _user: Annotated[dict[str, Any], Depends(_network)] = ...,
) -> dict[str, Any]:
    cfg = _db_required()
    q = _normalized(username)
    with db_connection(cfg) as conn:
        with conn.cursor() as cur:
            if q:
                cur.execute(
                    """
                    SELECT ID, Username, Password, Departamento, Cargo
                    FROM users
                    WHERE Username LIKE %s
                    ORDER BY ID ASC
                    """,
                    (f"%{q}%",),
                )
            else:
                cur.execute(
                    """
                    SELECT ID, Username, Password, Departamento, Cargo
                    FROM users
                    ORDER BY ID ASC
                    """
                )
            rows = cur.fetchall()
    return {"users": rows}


@router.post("/users")
def create_user(
    body: UserCreateBody,
    _user: Annotated[dict[str, Any], Depends(_network)] = ...,
) -> dict[str, Any]:
    cfg = _db_required()
    username = _normalized(body.username)
    if not username:
        raise HTTPException(400, "Username es obligatorio")
    with db_connection(cfg) as conn:
        try:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO users (`Username`, `Password`, `Departamento`, `Cargo`)
                    VALUES (%s, %s, %s, %s)
                    """,
                    (
                        username,
                        _normalized(body.password),
                        _normalized(body.departamento) or None,
                        _normalized(body.cargo) or None,
                    ),
                )
                new_id = cur.lastrowid
            conn.commit()
        except Exception as exc:
            conn.rollback()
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
    if not fields:
        raise HTTPException(400, "No hay campos para actualizar")

    with db_connection(cfg) as conn:
        try:
            with conn.cursor() as cur:
                params.append(user_id)
                cur.execute(f"UPDATE users SET {', '.join(fields)} WHERE ID=%s", tuple(params))
                affected = cur.rowcount
            conn.commit()
        except Exception as exc:
            conn.rollback()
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

    inserted = 0
    updated = 0
    errors: list[str] = []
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
                try:
                    cur.execute(
                        """
                        INSERT INTO users (`Username`, `Password`, `Departamento`, `Cargo`)
                        VALUES (%s, %s, %s, %s)
                        ON DUPLICATE KEY UPDATE
                          `Password`=VALUES(`Password`),
                          `Departamento`=VALUES(`Departamento`),
                          `Cargo`=VALUES(`Cargo`)
                        """,
                        (username, password, departamento, cargo),
                    )
                    # mysql affected rows: 1 insert, 2 update on duplicate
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
    if errors:
        raise HTTPException(400, {"error": "Errores en CSV", "details": errors[:20]})
    return {"ok": True, "inserted": inserted, "updated": updated}
