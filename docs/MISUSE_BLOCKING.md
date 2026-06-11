# Bloqueo por mal uso (Sprint 3 — §4)

## Criterios de mal uso (diseño)

| Criterio | Fuente de datos | Acción propuesta | Estado |
|----------|-----------------|------------------|--------|
| Sitio con tráfico anómalo | Analytics `sites-ranking` | Bloquear URL en `SOC_URL_BLOCKLIST` | Manual desde Analytics |
| Usuario con muchas visitas / dominios sospechosos | Analytics por `user_label` | Desactivar en `users` + IP en `SOC_BLOCKLIST` | Manual desde Analytics |
| IP conocida maliciosa | SOC / Analytics | Bloqueo IP (política 99) | Implementado |
| Equipo por MAC | Tabla clientes Forti / DHCP | Bloqueo MAC en `SOC_BLOCKLIST` + política **98** (LAN) | Implementado (requiere baseline FP4-LAN en FortiOS 6.2) |
| Intentos RADIUS fallidos repetidos | Syslog / `user_auth_events` | (futuro) regla automática | Pendiente |
| Horario no permitido | Política Forti / calendario | (futuro) política programada | Pendiente |
| Consumo de ancho de banda umbral | `traffic_sessions` agregado | (futuro) job `evaluate` | Pendiente |

## Persistencia

Tabla `blocked_devices` (RDS):

- Tipos: `ip`, `mac`, `url`, `user`
- Campos: `reason`, `source`, `blocked_by`, `fortigate_applied`, `status`, timestamps
- Migración: `scripts/migrate_blocked_devices.py`

## API

| Método | Ruta | Descripción |
|--------|------|-------------|
| GET | `/api/soc/blocks/ips` | Lista IPv4 (`items: [{ip, comment}]`) |
| GET | `/api/soc/blocks/macs` | Lista MAC (`items: [{mac, comment}]`) |
| GET | `/api/soc/blocks/audit` | Historial BD |
| POST | `/api/soc/blocks/mac` | Bloqueo MAC (+ comentario → auditoría) |
| DELETE | `/api/soc/blocks/mac/{mac}` | Desbloqueo MAC (`aa:bb:…` o `MAC-…`) |
| POST | `/api/soc/blocks/enforce` | Unificado (`block_type`, `target`, `source`) |
| POST/DELETE | `/api/soc/blocks/ips`, `/urls` | Bloqueo/desbloqueo + auditoría |

El **comentario** en listados prioriza el texto guardado en `blocked_devices`; si no hay, usa el `comment` del objeto FortiGate.

Permiso: `soc:action` (o `dashboard:action` legacy).

## Bloqueo MAC (FortiOS 6.2 / FGT-50E)

- El objeto de dirección debe crearse con **`start-mac`** y **`end-mac`** (no solo `macaddr`; eso devuelve HTTP 500 en 6.2).
- La política **99** (`wan1` → `lan`) aplica a IPs maliciosas **entrantes**; las MAC de usuarios en campus requieren la política **98** `SOC-Auto-Block-LAN-Sources` (baseline `FP4-LAN`).
- Tras actualizar el backend en AWS: `deploy/aws-backup/deploy-soc-aws.ps1` y, si falta la política 98, aplicar baseline FP4-LAN desde el panel o `python scripts/fortigate_baseline.py`.

## Fuentes `source` / `reason`

- `source`: `soc_panel`, `analytics`, `auto` (reservado)
- `reason`: `manual`, `misuse_analytics`, `policy`
