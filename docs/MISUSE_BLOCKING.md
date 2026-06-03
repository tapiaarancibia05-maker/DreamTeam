# Bloqueo por mal uso (Sprint 3 — §4)

## Criterios de mal uso (diseño)

| Criterio | Fuente de datos | Acción propuesta | Estado |
|----------|-----------------|------------------|--------|
| Sitio con tráfico anómalo | Analytics `sites-ranking` | Bloquear URL en `SOC_URL_BLOCKLIST` | Manual desde Analytics |
| Usuario con muchas visitas / dominios sospechosos | Analytics por `user_label` | Desactivar en `users` + IP en `SOC_BLOCKLIST` | Manual desde Analytics |
| IP conocida maliciosa | SOC / Analytics | Bloqueo IP (política 99) | Implementado |
| Equipo por MAC | Tabla clientes Forti / DHCP | Bloqueo MAC en `SOC_BLOCKLIST` | Implementado |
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
| GET | `/api/soc/blocks/audit` | Historial BD |
| POST | `/api/soc/blocks/mac` | Bloqueo MAC |
| DELETE | `/api/soc/blocks/mac/{mac}` | Desbloqueo MAC |
| POST | `/api/soc/blocks/enforce` | Unificado (`block_type`, `target`, `source`) |
| POST/DELETE | `/api/soc/blocks/ips`, `/urls` | Registran auditoría al bloquear |

Permiso: `soc:action` (o `dashboard:action` legacy).

## Fuentes `source` / `reason`

- `source`: `soc_panel`, `analytics`, `auto` (reservado)
- `reason`: `manual`, `misuse_analytics`, `policy`
