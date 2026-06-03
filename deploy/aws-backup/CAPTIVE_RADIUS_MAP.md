# Mapeo portal cautivo + RADIUS (Forti_Dream → AWS)

Actualizado tras depuración en backend `34.231.132.86`.

## Flujo esperado

```mermaid
sequenceDiagram
    participant C as Cliente LAN
    participant F as FortiGate
    participant R as FreeRADIUS AWS
    participant D as RDS MySQL

    C->>F: HTTP (cualquier web)
    F->>C: Redirect pagina cautiva Forti
    C->>F: Usuario + password
    F->>R: RADIUS Access-Request UDP 1812
    R->>D: SQL radcheck / users
    R->>F: Access-Accept + Fortinet-Group-Name
    F->>C: Redirect post-login + navegacion
```

## Componentes

| Capa | Objeto | Valor / rol |
|------|--------|-------------|
| RADIUS servidor Forti | `RDS_RADIUS` | `34.231.132.86:1812`, secret lab, `source-ip`/`nas-ip` `192.168.1.101` |
| Grupo cautivo | `FL_RADIUS_CP` | `firewall`, miembro `RDS_RADIUS`, match `group-name=*` |
| Grupo legacy (no usar) | `RDS_CAPTIVE_GROUP` | Duplicado; mismo RADIUS |
| Interfaces | `lan`…`lan5` | `security-mode=captive-portal`, `security-groups=[FL_RADIUS_CP]` |
| Políticas salida | `4`–`8` | `auth-path=enable`, grupo `FL_RADIUS_CP`, NAT enable |
| Política éxito | `3` `FL-Captive-Success-Page` | Acceso a backend `:8000` (opcional) |
| AWS FreeRADIUS | `freeradius` | Clientes `186.78.0.0/16`, `192.168.0.0/16` |
| RDS | `users` + `radcheck` | `cri.tapiaa@duocuc`, `gi.borzone@duocuc` / `Duoc.2026` |

## Problema del “popup” (corregido)

| Síntoma | Causa | Corrección |
|---------|-------|------------|
| Popup nativo del navegador pidiendo usuario/clave | `auth-http-basic=enable` en `user/setting` | **`auth-http-basic=disable`** |
| Formulario tipo “registro” (email) | FortiOS 6.2 fija `user-id=email` en grupos cautivos | Usar el campo email con el **username RADIUS** (`cri.tapiaa@duocuc`) |

`diagnose test authserver radius` valida RADIUS; el portal cautivo es independiente y requiere HTTP Basic desactivado.

## Scripts

| Script | Uso |
|--------|-----|
| `map_captive_radius_full.py` | Mapeo + hallazgos |
| `depurate_captive_portal_radius.py` | Aplica corrección estándar |
| `fix_fortigate_captive_aws_full.py` | Sync RADIUS AWS (ya sin HTTP Basic) |

```bash
cd FortiLink-Dash-Backend && . .venv/bin/activate
python3 scripts/map_captive_radius_full.py
python3 scripts/depurate_captive_portal_radius.py
```

## Caso especial: interfaz `lan` (hard-switch `192.168.10.x`)

| Diferencia vs `lan3` | Efecto |
|----------------------|--------|
| Tipo **hard-switch** (no physical) | Misma config cautiva en API, pero más sensible a admin HTTP |
| `allowaccess` tenía **http https** | El navegador mostraba popup de login **admin** en `192.168.10.99`, no el portal cautivo |
| Política **3** (prioridad 3) incluía `lan` → backend `:8000` | Podía interferir antes que la política **5** (cautivo) |

**Corrección aplicada** (`fix_lan_captive_hard_switch_lab.py`):

- `lan` → `allowaccess`: solo `ping ssh`
- Política **3**: quitado `lan` del `srcintf`; `captive-portal-exempt=enable`
- Política **5**: reforzada para `lan` → `wan1` + `auth-path` + `FL_RADIUS_CP`

## Prueba en cliente

1. Red **lan** (`192.168.10.x`), **lan3** (`192.168.30.x`) o **lan4** (`192.168.40.x`).
2. Abrir `http://neverssl.com` (o cualquier HTTP).
3. Debe aparecer **página web del Forti** (no popup del navegador).
4. Login: `cri.tapiaa@duocuc` / `Duoc.2026` (en campo email si la UI lo muestra así).
5. Tras login → redirect Google o navegación normal.

## Verificación Forti CLI

```
diagnose test authserver radius RDS_RADIUS pap cri.tapiaa@duocuc Duoc.2026
```

Debe mostrar `succeeded` y `Group membership(s) - *`.
