# FortiLink Dash — laboratorio local

> **Nota (2026-06):** el entorno **activo de producto** es **AWS v3** — ver [`AWS_V3_OPERACION.md`](../../AWS_V3_OPERACION.md). Este stack aplica cuando las VMs `.109`–`.112` estén encendidas en campus.

## VMs

| Rol | IP | Servicio |
|-----|-----|----------|
| Frontend | `192.168.1.109` | Next.js `:9002` |
| Backend | `192.168.1.110` | FastAPI `:8000` + **FreeRADIUS `:1812`** |
| Syslog | `192.168.1.111` | rsyslog `514/6514` + ingesta |
| Base de datos | `192.168.1.112` | MariaDB `logs_seguridad` |

## URLs

- Dashboard: http://192.168.1.109:9002/dashboard
- API: http://192.168.1.110:8000

## FreeRADIUS (portal cautivo)

- Servicio: `freeradius` en `.110`, puertos **1812/1813/udp**
- BD: vista `radcheck` en MariaDB `.112` (tabla `users`)
- Secreto compartido FortiGate ↔ RADIUS: `FortiLink_Radius_Lab_2025!`
- FortiGate: objeto `RDS_RADIUS` → servidor `192.168.1.110`

Prueba local en backend:

```bash
radtest cri.tapiaa@duocuc Duoc.2026 127.0.0.1 0 FortiLink_Radius_Lab_2025!
# Access-Accept
```

Reinstalar/configurar RADIUS:

```bash
sudo bash deploy/local/setup-freeradius-lab.sh   # en .110, tras copiar repo
sudo python3 /tmp/patch_sql.py
sudo python3 /tmp/patch_radius_filter_lab.py
```

## Credenciales BD (lab)

```
DB_HOST=192.168.1.112
DB_USER=fortilink
DB_PASSWORD=FortiLink_Lab_2025!
DB_NAME=logs_seguridad
```

## Auth dashboard (RBAC)

- JWT: `/api/auth/login`, `/api/auth/me`
- Tabla `dashboard_users` en MariaDB `.112` (misma BD que analytics/RADIUS)
- UI: `/dashboard/configuracion/usuarios-dashboard` (permiso `dashboard_users:manage`)
- Permisos granulares: `permissions_json` + roles administrador / supervisor / usuario
- Scripts: `finish-dashboard-auth-lab.ps1`, `migrate_permissions_column.py`, `seed_dashboard_admin.py`

## MariaDB al reiniciar (.112)

```bash
# En la VM .112
sudo bash deploy/local/setup-mariadb-autostart.sh
```

## Reintegrar tras cambios

```powershell
$env:FORTILINK_VM_PASSWORD = 'Duoc.2025'
.\deploy\local\integrate-lab.ps1
```

FreeRADIUS: ver [`FREERADIUS_LAB_NOTES.md`](FREERADIUS_LAB_NOTES.md) (no sobrescribir SQL sin parches).

FortiGate syslog (UDP → VM syslog):

```bash
# En backend .110
export FORTILINK_SYSLOG_SERVER=192.168.1.111
python scripts/configure_fortigate_syslog_udp.py
```

## FortiGate

- API: `192.168.1.101:8443`
- Syslog lab: `192.168.1.111:514` (UDP)
