from __future__ import annotations

import json
from typing import Any, Literal

DashboardRole = Literal["administrador", "supervisor", "usuario"]

VALID_ROLES: frozenset[str] = frozenset({"administrador", "supervisor", "usuario"})

ALL_PERMISSIONS: frozenset[str] = frozenset(
    {
        "dashboard:view",
        "dashboard:action",
        "datacenter:view",
        "cisco:view",
        "cisco:action",
        "analytics:view",
        "soc:view",
        "soc:action",
        "network_users:manage",
        "dashboard_users:manage",
        "fortigate:config",
        "fortigate:admin_actions",
    }
)

PERMISSION_LABELS: dict[str, str] = {
    "dashboard:view": "Ver panel FortiGate (interfaces y clientes)",
    "dashboard:action": "Modificar interfaces FortiGate (columna Acción)",
    "datacenter:view": "Ver topología Data Center (ISP → Forti → Cisco)",
    "cisco:view": "Ver panel Cisco (interfaces switch)",
    "cisco:action": "Administrar puertos Cisco (shutdown/descripción)",
    "analytics:view": "Ver Analytics de red",
    "soc:view": "Ver cumplimiento SOC y listas de bloqueo",
    "soc:action": "Bloquear y desbloquear IP/URL/puerto en FortiGate",
    "network_users:manage": "Gestionar usuarios de red (portal cautivo)",
    "dashboard_users:manage": "Gestionar usuarios del dashboard y permisos",
    "fortigate:config": "Ver configuración activa del FortiGate",
    "fortigate:admin_actions": "Gestión avanzada del dispositivo",
}

ROLE_PERMISSIONS: dict[str, frozenset[str]] = {
    "administrador": ALL_PERMISSIONS,
    "supervisor": frozenset(
        {
            "dashboard:view",
            "dashboard:action",
            "datacenter:view",
            "cisco:view",
            "cisco:action",
            "analytics:view",
            "soc:view",
            "soc:action",
            "network_users:manage",
        }
    ),
    "usuario": frozenset({"dashboard:view", "datacenter:view", "cisco:view"}),
}


def permissions_for_role(role: str) -> frozenset[str]:
    return ROLE_PERMISSIONS.get(role, frozenset())


def parse_permissions_json(raw: Any) -> list[str] | None:
    if raw is None:
        return None
    if isinstance(raw, (bytes, bytearray)):
        raw = raw.decode("utf-8")
    if isinstance(raw, str):
        if not raw.strip():
            return None
        data = json.loads(raw)
    else:
        data = raw
    if not isinstance(data, list):
        return None
    out: list[str] = []
    for item in data:
        key = str(item).strip()
        if key in ALL_PERMISSIONS and key not in out:
            out.append(key)
    return out


def validate_permission_list(perms: list[str]) -> list[str]:
    invalid = [p for p in perms if p not in ALL_PERMISSIONS]
    if invalid:
        raise ValueError(f"Permisos invalidos: {', '.join(invalid)}")
    seen: list[str] = []
    for p in perms:
        if p not in seen:
            seen.append(p)
    return seen


_SOC_ADMIN = frozenset({"soc:view", "soc:action"})


def effective_permissions(role: str, custom: list[str] | None) -> frozenset[str]:
    if custom is not None:
        perms = frozenset(validate_permission_list(custom))
    else:
        perms = permissions_for_role(role)
    if role == "administrador":
        perms = perms | _SOC_ADMIN
    return perms


def has_permission(role: str, permission: str, custom: list[str] | None = None) -> bool:
    return permission in effective_permissions(role, custom)


def permission_catalog() -> list[dict[str, str]]:
    return [
        {"id": pid, "label": PERMISSION_LABELS.get(pid, pid)}
        for pid in sorted(ALL_PERMISSIONS)
    ]
