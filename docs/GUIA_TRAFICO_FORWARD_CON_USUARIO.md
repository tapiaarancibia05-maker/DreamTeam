# Tráfico forward con usuario en analytics — Guía

## ¿Se puede solucionar?

**Sí**, en el FortiGate y en el flujo de logs. No requiere VPN ni licencias extra de analytics en RDS.

Los gráficos de **dominios** y **servicios** usan filas en `traffic_sessions` con:

- `type=traffic` y `subtype=forward`
- Campo `user="usuario@duocuc"` (usuario autenticado en portal cautivo)
- `service`, `dstname` / `dstip`, bytes, etc.

## Qué faltaba

| Problema | Causa |
|----------|--------|
| Solo `sin_usuario` en gráficos | Casi todos los logs eran `subtype=local` (tráfico al firewall) o `deny` en `wan1` |
| Login no aparecía como “navegación” | Los logins van como `event/user`, no como `traffic` (ya se ingestan como `AUTH` para el treemap) |
| Políticas sin log completo | Políticas 5/6/7 tenían `logtraffic=utm` o `logtraffic-start=disable` |

## Qué se configuró (producción)

Políticas de salida a Internet (`policyid` 5, 6, 7):

| Policy | Origen | Destino | Cambio |
|--------|--------|---------|--------|
| 5 | lan | wan1 | `logtraffic=all`, `logtraffic-start=enable` |
| 6 | lan2 | wan1 | `logtraffic=all`, `logtraffic-start=enable` |
| 7 | lan3 | wan1 | `logtraffic=all`, `logtraffic-start=enable` |

Script: `FortiLink-Dash-Backend/scripts/configure_fortigate_forward_logging.py`

Syslog FortiGate → `52.4.87.6:514` (UDP) → `fortigate.log` → ingesta cada 1 min → RDS.

## Qué debe hacer el usuario de red

1. Conectarse al Wi‑Fi de **lan2** o **lan3** (portal cautivo).
2. Autenticarse con usuario de `users` (ej. `cri.tapiaa@duocuc`).
3. **Navegar** (HTTP/HTTPS, DNS) unos minutos.
4. En el dashboard: **Analytics → 7 días** (o 24 h tras unos minutos de tráfico nuevo).

Sin paso 1–3 no habrá logs `forward` con `user=`.

## Cómo validar en servidor syslog

```bash
# En EC2 syslog — debe aparecer subtype=forward y user=
sudo grep 'subtype="forward"' /var/log/fortigate/fortigate.log | grep 'user="' | tail -5
```

## Cómo validar en RDS

```sql
SELECT user_name, service, domain, src_intf, COUNT(*) c
FROM traffic_sessions
WHERE src_intf IN ('lan2', 'lan3', 'lan')
  AND user_name IS NOT NULL AND user_name != ''
  AND service != 'AUTH'
GROUP BY 1,2,3,4
ORDER BY c DESC
LIMIT 20;
```

## Ranking «Sitios más visitados por usuario»

- El parser guarda el sitio desde **`dstname`** del log FortiGate (ej. `th.bing.com`, `assets.msn.com`).
- El ranking **no muestra IPs** ni tráfico DNS (resolvers como `ns1.movistar.cl` se excluyen).
- Si tras una migración antigua faltan dominios: ejecutar en backend con acceso RDS:

```bash
python scripts/backfill_domain_from_raw.py
```

## Limitaciones conocidas

- **FortiOS 6.2 / FGT50E**: sin licencias UTM avanzadas; `logtraffic=all` igual registra sesiones forward básicas.
- **Dominio en log**: en forward suele venir `dstname`; sin él no hay fila en el ranking por usuario (sí puede aparecer como `ip:` en «Destinos globales»).
- **Retraso**: hasta ~1 minuto (timer de ingesta) + filtro de tiempo en la UI.

## Relación `users` ↔ gráficos

- `users` (RDS) → portal cautivo / RADIUS.
- `traffic_sessions.user_name` → lo que escribe FortiGate en el log (debe coincidir tras normalización `@duocuc` / `@duocuc.cl`).
