# Tras tareas A y B — checklist lab

## B — FortiGate (hecho desde backend `.110`)

| Parámetro | Valor aplicado |
|-----------|----------------|
| Syslog UDP | `192.168.1.110:514` (fallback; ver A) |
| RADIUS `RDS_RADIUS` | `192.168.1.110:1812` |
| Portal cautivo redirect | `http://192.168.1.110:8000/conexion-exitosa` |
| Políticas actualizadas | 4, 5, 6, 7, 8 |

Cuando **`.111`** esté arriba, volver syslog al syslog dedicado:

```bash
# En backend .110
export FORTILINK_SYSLOG_SERVER=192.168.1.111
python3 ~/FortiLink-Dash-Backend/scripts/configure_fortigate_syslog_udp.py
```

## A — Syslog / ingesta (pendiente VMs)

| VM | Estado detectado | Acción |
|----|------------------|--------|
| `.111` Syslog | Apagada o sin red | **Encender** en VirtualBox |
| `.112` BD | Ping OK, **SSH y MariaDB cerrados** | Encender VM y: `sudo systemctl start mariadb ssh` |
| `.110` Backend | API activa; ingesta instalada en fallback | OK cuando `.112` responda en 3306 |
| `.109` Frontend | Servicio activo | Verificar puerto 9002 tras reinicio |

### Cuando `.111` y `.112` estén arriba

```powershell
$env:FORTILINK_VM_PASSWORD = 'Duoc.2025'
.\deploy\local\integrate-lab.ps1
.\deploy\local\restart-and-verify-lab.ps1
```

Luego en backend `.110`:

```bash
export FORTILINK_SYSLOG_SERVER=192.168.1.111
python3 scripts/configure_fortigate_syslog_udp.py
```

### Fallback temporal (ya preparado en `.110`)

- rsyslog + `/var/log/fortigate/fortigate.log`
- `fortilink-ingest.timer` en `/opt/fortilink-ingest`
- FortiGate syslog apunta a **`.110`** hasta mover a `.111`

Script: `deploy/local/setup-ingest-backend-fallback.sh`

## Validación final

- [ ] `http://192.168.1.110:8000/api/users` → 200 (requiere `.112` MariaDB)
- [ ] `http://192.168.1.109:9002/dashboard` → 200
- [ ] `radtest` en `.110` → Access-Accept
- [ ] Tráfico Forti → crece `traffic_sessions` en `.112`
