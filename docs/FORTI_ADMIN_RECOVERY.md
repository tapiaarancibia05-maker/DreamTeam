# Recuperación acceso admin FortiGate (GUI / HTTPS)

> Incidente lab **2026-06-03**: script `enable_aws_ssh_for_cisco_jump.py` dejó `wan1` solo con `allowaccess ssh` (sin **https**) y `local-in-policy` restringida solo a IP AWS. Resultado: no cargaba `https://fortidream.fortiddns.com:8443/`.

## Síntomas

- No abre la GUI por DDNS ni por IP pública.
- Desde consola serial/USB el equipo sigue en línea (`execute ping 8.8.8.8` OK).

## Restauración por consola (recomendado)

```text
config system interface
    edit "wan1"
        set allowaccess ping https ssh snmp http
    next
end

config firewall local-in-policy
    edit 1
        set srcaddr "all"
        set dstaddr "all"
        set action accept
        set service "ALL"
        set schedule "always"
    next
    delete 2
end
```

Opcional (quitar reglas añadidas para Cisco/AWS):

```text
config firewall policy
    delete 15
end
```

(`15` = id de `FL_AWS_to_Forti_SSH` si existe; verificar con `show firewall policy | grep FL_AWS`.)

## Verificación

```text
show system interface wan1
show firewall local-in-policy
```

Debe verse `allowaccess` con **https** y local-in 1 con `srcaddr "all"` (o al menos tu IP / rango de gestión).

## Prevención (scripts Cisco en AWS)

- **No** ejecutar `enable_aws_ssh_for_cisco_jump.py` sin revisar salida en `wan1`.
- Preferir consola o API con lectura previa de `show system interface wan1`.
- Revertir desde API (solo si la API sigue respondiendo): `python scripts/revert_forti_cisco_jump.py`
- Emergencia API: `python scripts/restore_forti_admin_access.py` (local-in `all` + https en wan1).

## Gestión por LAN

La IP `192.168.1.101` depende de la interfaz LAN correcta (`show system interface`). La interfaz `lan` del hard-switch suele ser `192.168.10.99`, no `192.168.1.101`.

---

Ver también: `docs/CISCO_AWS_FORTI_JUMP.md`, `AWS_V3_OPERACION.md`.
