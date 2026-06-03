# Checklist portal cautivo — todas las LANs (§5)

## Verificación API (sin PC)

En el servidor backend o PC con `.env.local` hacia Forti:

```bash
cd FortiLink-Dash-Backend && . .venv/bin/activate
python3 scripts/verify_captive_all_lans.py
```

Si hay fallos:

```bash
python3 scripts/fix_fortigate_captive_aws_full.py
python3 scripts/verify_captive_all_lans.py
```

## Prueba física por VLAN

| LAN | Subred típica | IP Forti | Prueba |
|-----|---------------|----------|--------|
| lan | 192.168.10.0/24 | .10.99 | HTTP neverssl.com → formulario Forti (no popup) |
| lan2 | 192.168.20.0/24 | .20.99 | Igual |
| lan3 | 192.168.30.0/24 | .30.99 | Igual |
| lan4 | 192.168.40.0/24 | .40.99 | Igual |
| lan5 | 192.168.50.0/24 | .50.99 | Igual |

Credenciales de prueba: usuarios en RDS `users` / panel **Usuarios de red**.

Tras login: redirect configurado (Google o `/conexion-exitosa`).

## Caso `lan` (hard-switch)

Ver `CAPTIVE_RADIUS_MAP.md` — sin `http/https` en `allowaccess` de `lan`.

## RADIUS AWS

- Servidor Forti: `RDS_RADIUS` → `34.231.132.86:1812`
- `diagnose test authserver radius RDS_RADIUS` en Forti CLI
