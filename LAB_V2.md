# FortiLink Dash — Laboratorio v2 (local)

> **Superseded (operación 2026-06):** el producto en uso es **AWS v3** (`AWS_V3_OPERACION.md`, IPs `34.231.x` / `32.192.x`). Este documento conserva el lab físico `.109`–`.112` para campus y respaldo histórico.

**Versión:** `lab-v2` (2026-05-22)  
**Estado:** VMs apagadas por política; código y despliegue en **nube v3**  
**Release actual:** ver [`RELEASE_v3.0.0.md`](RELEASE_v3.0.0.md)

---

## Separación lab vs producción

| Entorno | Infraestructura | Git / despliegue |
|---------|-----------------|------------------|
| **Producción** | EC2 `34.192.212.126`, `54.243.81.170`, syslog `52.4.87.6`, RDS AWS | Rama `main`, tag respaldo; no tocar hasta validación explícita |
| **Lab v2** | VMs `192.168.1.109`–`112`, FortiGate `192.168.1.101` | Trabajo local en este repo + scripts `deploy/local/` |

Regla: cambios de lab **no se suben a producción** hasta revisión y ventana de despliegue acordada.

---

## Arquitectura lab v2

```
FortiGate 192.168.1.101
  ├─ RADIUS ──────────────► Backend .110:1812 (FreeRADIUS)
  ├─ Syslog UDP :514 ─────► Syslog .111 (rsyslog)
  └─ API FortiGate ───────► Backend .110:8000

Frontend .109:9002 ──API──► Backend .110:8000 ──MySQL──► MariaDB .112
Syslog .111 ──ingesta timer──► MariaDB .112 (traffic_sessions, …)
```

| VM | IP | Rol |
|----|-----|-----|
| Frontend | `192.168.1.109` | Next.js `:9002` |
| Backend | `192.168.1.110` | FastAPI `:8000`, FreeRADIUS `:1812` |
| Syslog | `192.168.1.111` | rsyslog `514/6514`, `fortilink-ingest.timer` |
| BD | `192.168.1.112` | MariaDB `logs_seguridad` (réplica RDS) |

---

## URLs

- Dashboard: http://192.168.1.109:9002/dashboard  
- API: http://192.168.1.110:8000  

---

## Credenciales y secretos (solo lab)

Plantillas en `deploy/local/` (no commitear `.env.local` con claves reales si se rotan):

| Uso | Archivo plantilla |
|-----|-------------------|
| Backend + Forti API | `FortiLink-Dash-Backend/.env.local` (en PC y VM `.110`) |
| BD backend/ingesta | `deploy/local/fortilink-backend-db-lab.env` |
| Ingesta syslog | `deploy/local/fortilink-ingest-lab.env` |

| Variable | Valor lab |
|----------|-----------|
| `DB_HOST` | `192.168.1.112` |
| `DB_USER` / `DB_PASSWORD` | `fortilink` / `FortiLink_Lab_2025!` |
| `DB_NAME` | `logs_seguridad` |
| RADIUS secreto Forti ↔ `.110` | `FortiLink_Radius_Lab_2025!` |
| `FORTILINK_SYSLOG_SERVER` | `192.168.1.111` |

---

## Scripts de despliegue e integración

| Script | Función |
|--------|---------|
| `deploy/local/deploy-lab-from-github.ps1` | Despliega backend/frontend en `.110` / `.109` |
| `deploy/local/integrate-lab.ps1` | Enlaza `.env`, CORS, syslog→BD |
| `deploy/local/setup-syslog-lab.sh` | Réplica syslog AWS en `.111` |
| `deploy/local/setup-mariadb-lab.sh` + `restore-rds-lab.sh` | MariaDB + dump RDS en `.112` |
| `deploy/local/setup-freeradius-lab.sh` | FreeRADIUS en `.110` |
| `deploy/local/restart-and-verify-lab.ps1` | Reinicio y validación de servicios |
| `deploy/local/patch_sql.py` | Módulo SQL FreeRADIUS → `.112` |
| `deploy/local/patch_radius_filter_lab.py` | Realm `@duocuc` en filtro RADIUS |

Detalle operativo: `deploy/local/LAB_STACK.md`

---

## FortiGate (lab)

### Dos caminos (no mezclar en la misma variable)

| Uso | Destino | Cuándo |
|-----|---------|--------|
| **API del dashboard** (backend → Forti) | `fortidream.fortiddns.com:8443` | VMs en tu PC, demo en la universidad, cualquier red con salida a Internet |
| **RADIUS portal cautivo** | `192.168.1.110:1812` | Forti y VMs en la misma LAN física del lab |
| **Syslog** | `192.168.1.111:514` UDP | Idem (Forti envía logs a la VM syslog local) |

La GUI del Forti ya usa `https://fortidream.fortiddns.com:8443`. El backend debe usar el **mismo host:puerto** en `FORTIGATE_HOST` para que al levantar las VMs obtengas datos del Forti sin depender de estar en `192.168.1.0/24`.

Plantilla: `deploy/local/fortilink-fortigate-lab.env.example`

```bash
# En la VM .110, tras copiar API key:
python3 ~/deploy/local/patch-fortigate-host-ddns.py
python3 scripts/smoke_fortigate_lab.py
sudo systemctl restart fortilink-backend
```

| Parámetro | Valor lab (API) | Valor lab (datos en tiempo real) |
|-----------|-----------------|----------------------------------|
| API (`FORTIGATE_HOST`) | `fortidream.fortiddns.com:8443` | — |
| Syslog | — | `192.168.1.111:514` UDP |
| RADIUS `RDS_RADIUS` | — | `192.168.1.110`, secreto lab |

Respaldo solo en LAN: `FORTIGATE_HOST=192.168.1.101:8443` si el DDNS no responde en el aula.

Scripts (ejecutar desde backend `.110` con `.env.local`):

```bash
export FORTILINK_SYSLOG_SERVER=192.168.1.111
python scripts/configure_fortigate_syslog_udp.py

python scripts/configure_fortigate_radius_lab.py
```

---

## Checklist validado (lab v2)

- [x] RDS replicado en `.112` (~166k sesiones, `users`, `radcheck`)
- [x] Syslog + ingesta hacia `.112`
- [x] Backend API: `/api/users`, `/api/analytics/summary`, `/api/fortigate/health`
- [x] Frontend dashboard HTTP 200
- [x] FreeRADIUS: `radtest` → Access-Accept
- [x] FortiGate syslog y RADIUS apuntando a IPs lab

---

## Subida a producción (futuro)

Cuando lab v2 esté cerrado:

1. Revisar diff contra `backup-prod-20260521`.
2. Separar PR/commits: código app vs scripts infra vs config Forti.
3. No copiar secretos lab a EC2; mantener RDS y secretos prod.
4. Probar en ventana de mantenimiento: backend → RDS, syslog, RADIUS.

---

## Rama Git sugerida (opcional)

```bash
git checkout -b lab-v2
# trabajo local; merge a main solo cuando se apruebe producción
```
