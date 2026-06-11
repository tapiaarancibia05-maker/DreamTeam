# Cisco 2960 desde AWS — salto por FortiGate

## Problema

- El panel `/dashboard/cisco` llama al backend en EC2 (`34.231.132.86`).
- El switch está en `192.168.50.10` (red lan5 detrás del Forti).
- **No hay IPsec** Forti↔AWS en el lab actual → el EC2 no tiene ruta a `192.168.50.0/24`.
- Desde tu PC en campus, Telnet directo al switch sí funciona.

## Solución implementada

```mermaid
sequenceDiagram
  participant UI as Frontend AWS
  participant BE as Backend EC2
  participant FG as FortiGate
  participant SW as Cisco 2960

  UI->>BE: GET /api/cisco/interfaces
  BE->>FG: SSH :22 (admin CLI)
  FG->>SW: execute telnet 192.168.50.10 23
  SW-->>FG: show interfaces status
  FG-->>BE: salida Telnet
  BE-->>UI: JSON puertos
```

Código: `FortiLink-Dash-Backend/app/cisco_forti_jump.py`  
Variable clave: `CISCO_TRANSPORT=forti_ssh` (por defecto en plantilla AWS).

## Configuración en EC2 (`.env.local`)

```env
CISCO_TRANSPORT=forti_ssh
CISCO_LAN5_HOST=192.168.50.10
CISCO_SSH_USER=fortilink
CISCO_SSH_PASSWORD=<clave_lab>
CISCO_TELNET_PORT=23

FORTIGATE_SSH_HOST=fortidream.fortiddns.com
FORTIGATE_SSH_PORT=22
FORTIGATE_USERNAME=<admin_ssh>
FORTIGATE_PASSWORD=<clave_admin>
```

Opcional: reutilizar `FORTIGATE_HOST` solo para API; el salto SSH usa `FORTIGATE_SSH_HOST` (hostname sin puerto 8443).

Tras cambiar variables: reiniciar el servicio backend y `pip install paramiko`.

## Estado verificado (2026-06-11)

| Componente | Estado |
|------------|--------|
| API Forti `:8443` desde EC2 | OK |
| `wan1` allowaccess | `ping https ssh snmp http` |
| Política `FL_AWS_to_Forti_SSH` | OK (id 15) |
| `local-in-policy` `FL_AWS_BACKEND_SSH` | OK (id 2, wan1) |
| SSH `:22` EC2 → DDNS | **Falla** (`Connection reset`, sin banner Forti) |
| Puertos `2222`/`8022` en DDNS | Connection refused (sin DNAT en CPE) |

**Conclusión:** el Forti está listo; falta que el **CPE/router** entregue SSH al FortiGate (no al dropbear del router).

Script de diagnóstico en EC2:

```bash
python scripts/diagnose_cisco_forti_path.py
```

## Diagnóstico típico (AWS)

| Síntoma | Causa probable |
|---------|----------------|
| TCP :22 OK pero `Connection reset` en SSH | El **router/CPE** (dropbear) acepta la conexión solo desde ciertas IPs; el tráfico **no llega al SSH del Forti**. |
| API `:8443` OK desde EC2 | Normal; el salto por SSH en `:22` puede seguir fallando. |
| `local-in-policy` correcta y aún falla | Revisar **CPE/port-forward**, no solo Forti. |

**Arreglo en CPE (obligatorio para acceso vía Forti):**

1. **Port forwarding (DNAT):** IP pública del lab, puerto **22** → IP wan1 del Forti, puerto **22**.
2. **Firewall CPE:** permitir origen **`34.231.132.86/32`** hacia ese forward (solo backend AWS).
3. **Verificación desde EC2:** el banner SSH debe ser del Forti (no `dropbear` del CPE).
4. **Alternativa (más segura):** en Forti `config system global` → `set admin-ssh-port 2222`; en CPE DNAT puerto público **2222** → Forti **2222**; en EC2 `.env.local` → `FORTIGATE_SSH_PORT=2222`.

El banner `SSH-2.0-dropbear` o `Connection reset` sin banner Forti indica que responde el CPE, no el FortiGate.

**Alternativa sin tocar CPE:** modo `CISCO_TRANSPORT=relay` + `scripts/cisco_campus_relay.py` en un PC del lab con túnel (ngrok/cloudflared). Ver variables `CISCO_RELAY_URL` y `CISCO_RELAY_API_KEY`.

## Incidente 2026-06-03 — pérdida de GUI

Un despliegue automático dejó `wan1` con **solo** `allowaccess ssh` y `local-in-policy` limitada a `FL_AWS_BACKEND_SSH`. La GUI en `:8443` dejó de responder hasta corregir por **consola**.

**No repetir** sin revisar `show system interface wan1` después del script.

Recuperación: `docs/FORTI_ADMIN_RECOVERY.md`.

## Checklist FortiGate (obligatorio)

| # | Acción |
|---|--------|
| 1 | En **wan1**: `allowaccess` debe incluir **https** y **ssh** (no solo `ssh`). |
| 2 | Política firewall: origen `34.231.132.86/32` (o grupo “AWS backend”), destino **Forti**, servicio **SSH**, ACCEPT. |
| 3 | Verificar desde CLI Forti (en campus): `execute telnet 192.168.50.10 23` → login `fortilink` → `SW-LAN5#`. |
| 4 | En EC2: `python scripts/test_cisco_forti_jump.py` → debe imprimir `OK SW-LAN5`. |

## Prueba API

```bash
curl -s -H "Authorization: Bearer <token>" http://34.231.132.86:8000/api/cisco/health
```

Respuesta esperada:

```json
{
  "online": true,
  "host": "192.168.50.10",
  "transport": "forti_ssh",
  "fortiJump": "fortidream.fortiddns.com"
}
```

## Modo directo (desarrollo en campus)

En `.env.local` de tu PC, si el backend corre local y alcanza lan5:

```env
CISCO_TRANSPORT=direct
```

## Alternativa futura

Si se habilita **IPsec Forti↔AWS** y ruta estática `192.168.50.0/24` en la VPC, puede usarse `CISCO_TRANSPORT=direct` sin salto SSH (menor latencia, menos dependencia del CLI Forti).
