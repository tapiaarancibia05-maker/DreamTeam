# FreeRADIUS en lab (.110) — no romper SQL

Tras `integrate-lab.sh` o reinstalación, **no** sobrescribir a ciegas `mods-available/sql` sin el parche del repo.

## Orden recomendado

1. `setup-freeradius-lab.sh` (instala paquetes).
2. `python3 deploy/local/patch_sql.py` — apunta RADIUS a MariaDB `.112`.
3. `python3 deploy/local/patch_radius_filter_lab.py` — realm `@duocuc`.
4. En backend: `python3 scripts/migrate_users_is_active.py` si usa columna `is_active` (vista `radcheck` solo activos).

## Validación

```bash
radtest usuario@duocuc password 127.0.0.1 0 FortiLink_Radius_Lab_2025!
```

## AWS v3

En producción activa el RADIUS corre en EC2 `34.231.132.86` contra **RDS**; estos scripts son para **VM lab** cuando se reenciendan `.109`–`.112`.
