from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.auth import hash_password, permissions_json_for_db, require_permission
from app.db import db_connection, get_db_config
from app.permissions import (
    ALL_PERMISSIONS,
    VALID_ROLES,
    effective_permissions,
    parse_permissions_json,
    permission_catalog,
    permissions_for_role,
    validate_permission_list,
)

router = APIRouter(tags=["dashboard-users"])

_admin = require_permission("dashboard_users:manage")

_USER_SELECT = """
    SELECT id, username, full_name, email, role, is_active, permissions_json,
           created_at, updated_at, last_login_at
    FROM dashboard_users
"""


class DashboardUserCreateBody(BaseModel):
    username: str = Field(min_length=3, max_length=120)
    password: str = Field(min_length=6, max_length=255)
    full_name: str | None = Field(default=None, max_length=200)
    email: str | None = Field(default=None, max_length=200)
    role: str = Field(default="usuario", max_length=32)
    is_active: bool = True
    permissions: list[str] | None = None
    use_role_defaults: bool = True


class DashboardUserUpdateBody(BaseModel):
    username: str | None = Field(default=None, min_length=3, max_length=120)
    password: str | None = Field(default=None, min_length=6, max_length=255)
    full_name: str | None = Field(default=None, max_length=200)
    email: str | None = Field(default=None, max_length=200)
    role: str | None = Field(default=None, max_length=32)
    is_active: bool | None = None
    permissions: list[str] | None = None
    use_role_defaults: bool | None = None


def _db_required():
    cfg = get_db_config()
    if not cfg:
        raise HTTPException(503, "Base de datos no configurada")
    return cfg


def _validate_role(role: str) -> str:
    r = role.strip().lower()
    if r not in VALID_ROLES:
        raise HTTPException(400, f"Rol invalido. Use: {', '.join(sorted(VALID_ROLES))}")
    return r


def _resolve_stored_permissions(
    role: str,
    body_permissions: list[str] | None,
    use_role_defaults: bool | None,
) -> tuple[str | None, list[str]]:
    if use_role_defaults is True or (use_role_defaults is None and body_permissions is None):
        perms = sorted(permissions_for_role(role))
        return None, perms
    if body_permissions is None:
        perms = sorted(permissions_for_role(role))
        return None, perms
    try:
        validated = validate_permission_list(body_permissions)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    if not validated:
        raise HTTPException(400, "Debe asignar al menos un permiso")
    return permissions_json_for_db(validated), validated


def _serialize(row: dict[str, Any]) -> dict[str, Any]:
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
        "createdAt": str(row.get("created_at") or ""),
        "updatedAt": str(row.get("updated_at") or ""),
        "lastLoginAt": str(row["last_login_at"]) if row.get("last_login_at") else None,
    }


def _user_has_dashboard_manage(role: str, permissions_json: Any) -> bool:
    custom = parse_permissions_json(permissions_json)
    return "dashboard_users:manage" in effective_permissions(role, custom)


def _count_other_active_managers(cur: Any, exclude_id: int) -> int:
    cur.execute(
        "SELECT id, role, permissions_json FROM dashboard_users WHERE is_active = 1 AND id != %s",
        (exclude_id,),
    )
    return sum(
        1
        for row in cur.fetchall()
        if _user_has_dashboard_manage(str(row["role"]), row.get("permissions_json"))
    )


def _effective_manage_after_update(
    row: dict[str, Any],
    *,
    role: str | None,
    is_active: bool | None,
    permissions: list[str] | None,
    use_role_defaults: bool | None,
) -> bool:
    final_role = role if role is not None else str(row["role"])
    final_active = is_active if is_active is not None else bool(row.get("is_active", 1))
    if not final_active:
        return False
    if use_role_defaults is True:
        custom = None
    elif permissions is not None:
        custom = permissions
    else:
        custom = parse_permissions_json(row.get("permissions_json"))
    return _user_has_dashboard_manage(final_role, custom)


def _guard_last_dashboard_manager(
    cur: Any,
    target_id: int,
    *,
    deactivate: bool = False,
    delete_user: bool = False,
    role: str | None = None,
    is_active: bool | None = None,
    permissions: list[str] | None = None,
    use_role_defaults: bool | None = None,
) -> None:
    cur.execute(
        "SELECT id, role, is_active, permissions_json FROM dashboard_users WHERE id = %s",
        (target_id,),
    )
    row = cur.fetchone()
    if not row:
        return
    currently_manages = _user_has_dashboard_manage(str(row["role"]), row.get("permissions_json"))
    if not currently_manages and not delete_user:
        return

    will_manage = False
    if delete_user or deactivate or is_active is False:
        will_manage = False
    else:
        will_manage = _effective_manage_after_update(
            row,
            role=role,
            is_active=is_active,
            permissions=permissions,
            use_role_defaults=use_role_defaults,
        )

    if currently_manages and not will_manage:
        others = _count_other_active_managers(cur, target_id)
        if others == 0:
            raise HTTPException(
                400,
                "No puede quitar el ultimo administrador activo con gestion de usuarios del dashboard",
            )


def _guard_self_permission_change(
    target_id: int,
    current: dict[str, Any],
    new_permissions: list[str] | None,
    use_role_defaults: bool | None,
) -> None:
    if target_id != current["id"]:
        return
    if use_role_defaults:
        return
    if new_permissions is None:
        return
    if "dashboard_users:manage" not in new_permissions:
        raise HTTPException(400, "No puede quitarse la gestion de usuarios del dashboard")


@router.get("/dashboard-users/permission-catalog")
def get_permission_catalog(
    _user: Annotated[dict[str, Any], Depends(_admin)],
) -> dict[str, Any]:
    return {"permissions": permission_catalog(), "all": sorted(ALL_PERMISSIONS)}


@router.get("/dashboard-users")
def list_dashboard_users(
    _user: Annotated[dict[str, Any], Depends(_admin)],
    username: str = "",
) -> dict[str, Any]:
    cfg = _db_required()
    q = username.strip()
    with db_connection(cfg) as conn:
        with conn.cursor() as cur:
            if q:
                cur.execute(
                    f"""
                    {_USER_SELECT}
                    WHERE username LIKE %s
                    ORDER BY id ASC
                    """,
                    (f"%{q}%",),
                )
            else:
                cur.execute(f"{_USER_SELECT} ORDER BY id ASC")
            rows = cur.fetchall()
    return {"users": [_serialize(r) for r in rows]}


@router.post("/dashboard-users")
def create_dashboard_user(
    body: DashboardUserCreateBody,
    _user: Annotated[dict[str, Any], Depends(_admin)],
) -> dict[str, Any]:
    cfg = _db_required()
    role = _validate_role(body.role)
    username = body.username.strip()
    use_defaults = body.use_role_defaults and body.permissions is None
    perm_json, _ = _resolve_stored_permissions(role, body.permissions, use_defaults)

    with db_connection(cfg) as conn:
        try:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO dashboard_users
                      (username, password_hash, full_name, email, role, is_active, permissions_json)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    """,
                    (
                        username,
                        hash_password(body.password),
                        (body.full_name or "").strip() or None,
                        (body.email or "").strip() or None,
                        role,
                        1 if body.is_active else 0,
                        perm_json,
                    ),
                )
                new_id = int(cur.lastrowid)
            conn.commit()
        except Exception as exc:
            conn.rollback()
            if "Duplicate" in str(exc) or "1062" in str(exc):
                raise HTTPException(409, "El nombre de usuario ya existe") from exc
            if "permissions_json" in str(exc) or "Unknown column" in str(exc):
                raise HTTPException(
                    503,
                    "Falta columna permissions_json. Ejecute scripts/add_dashboard_user_permissions.sql",
                ) from exc
            raise HTTPException(500, "No se pudo crear el usuario") from exc
    with db_connection(cfg) as conn:
        with conn.cursor() as cur:
            cur.execute(f"{_USER_SELECT} WHERE id = %s", (new_id,))
            row = cur.fetchone()
    return {"user": _serialize(row)}


@router.put("/dashboard-users/{user_id}")
def update_dashboard_user(
    user_id: int,
    body: DashboardUserUpdateBody,
    current: Annotated[dict[str, Any], Depends(_admin)],
) -> dict[str, Any]:
    cfg = _db_required()
    if user_id == current["id"] and body.is_active is False:
        raise HTTPException(400, "No puede desactivar su propia cuenta")
    if user_id == current["id"] and body.role and body.role != current["role"]:
        raise HTTPException(400, "No puede cambiar su propio rol")

    role_for_perms = _validate_role(body.role) if body.role else current["role"]
    if body.use_role_defaults is not None or body.permissions is not None:
        _guard_self_permission_change(
            user_id,
            current,
            body.permissions,
            body.use_role_defaults,
        )

    fields: list[str] = []
    values: list[Any] = []
    if body.username is not None:
        fields.append("username = %s")
        values.append(body.username.strip())
    if body.password:
        fields.append("password_hash = %s")
        values.append(hash_password(body.password))
    if body.full_name is not None:
        fields.append("full_name = %s")
        values.append(body.full_name.strip() or None)
    if body.email is not None:
        fields.append("email = %s")
        values.append(body.email.strip() or None)
    if body.role is not None:
        fields.append("role = %s")
        values.append(_validate_role(body.role))
    if body.is_active is not None:
        fields.append("is_active = %s")
        values.append(1 if body.is_active else 0)

    if body.use_role_defaults is True:
        fields.append("permissions_json = %s")
        values.append(None)
    elif body.permissions is not None:
        perm_json, validated = _resolve_stored_permissions(role_for_perms, body.permissions, False)
        _guard_self_permission_change(user_id, current, validated, False)
        fields.append("permissions_json = %s")
        values.append(perm_json)

    if not fields:
        raise HTTPException(400, "Sin cambios para aplicar")

    values.append(user_id)
    with db_connection(cfg) as conn:
        try:
            with conn.cursor() as cur:
                _guard_last_dashboard_manager(
                    cur,
                    user_id,
                    deactivate=body.is_active is False,
                    role=body.role,
                    is_active=body.is_active,
                    permissions=body.permissions,
                    use_role_defaults=body.use_role_defaults,
                )
                cur.execute(
                    f"UPDATE dashboard_users SET {', '.join(fields)} WHERE id = %s",
                    values,
                )
                if cur.rowcount == 0:
                    raise HTTPException(404, "Usuario no encontrado")
            conn.commit()
        except HTTPException:
            raise
        except Exception as exc:
            conn.rollback()
            if "Duplicate" in str(exc) or "1062" in str(exc):
                raise HTTPException(409, "El nombre de usuario ya existe") from exc
            if "permissions_json" in str(exc) or "Unknown column" in str(exc):
                raise HTTPException(
                    503,
                    "Falta columna permissions_json. Ejecute scripts/add_dashboard_user_permissions.sql",
                ) from exc
            raise HTTPException(500, "No se pudo actualizar") from exc

    with db_connection(cfg) as conn:
        with conn.cursor() as cur:
            cur.execute(f"{_USER_SELECT} WHERE id = %s", (user_id,))
            row = cur.fetchone()
    return {"user": _serialize(row)}


@router.delete("/dashboard-users/{user_id}")
def delete_dashboard_user(
    user_id: int,
    current: Annotated[dict[str, Any], Depends(_admin)],
) -> dict[str, Any]:
    if user_id == current["id"]:
        raise HTTPException(400, "No puede eliminar su propia cuenta")
    cfg = _db_required()
    with db_connection(cfg) as conn:
        with conn.cursor() as cur:
            _guard_last_dashboard_manager(cur, user_id, delete_user=True)
            cur.execute("DELETE FROM dashboard_users WHERE id = %s", (user_id,))
            if cur.rowcount == 0:
                raise HTTPException(404, "Usuario no encontrado")
        conn.commit()
    return {"ok": True, "id": user_id}
