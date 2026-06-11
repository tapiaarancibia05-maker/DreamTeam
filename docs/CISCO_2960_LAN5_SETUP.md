# Cisco 2960 lan5 — configuración real (SW-LAN5)

## Equipo

| Campo | Valor |
|-------|--------|
| Modelo | WS-C2960-8TC-L |
| IOS | `C2960-LANBASE-M` 12.2(35)SE5 |
| MAC base | `00:22:91:D8:83:80` |
| Gestión | VLAN 1 `192.168.50.10/24` |
| Gateway | `192.168.50.99` (Forti lan5) |
| Usuario | `fortilink` privilege 15 |
| Acceso remoto | **Telnet** (puerto 23) — SSH no habilitable en este IOS |

## Por qué no hay SSH

En este switch, incluso en modo `SW-LAN5#`, fallan:

- `crypto key generate rsa`
- `ip ssh …` / `show ip ssh`

Es una limitación práctica del binario/imagen en hardware (no aplica NETCONF). La evaluación usa **Ansible por Telnet**, válido en IOS clásico.

## Baseline aplicado (automatización Telnet)

Script: `automation/scripts/apply_lan5_baseline.py` (variables `CISCO_*`, sin guardar clave en Git).

| Elemento | Valor |
|----------|--------|
| `Gi0/1` | `description Uplink-FortiGate-lan5` |
| `Fa0/1` | `description PC-lab-gestion` |
| `line vty 0 4` y `5 15` | `login local`, `transport input telnet`, privilege 15 |
| Usuario | `fortilink` (clave solo en lab, no en repo) |

## VTY (configuración correcta)

```text
configure terminal
line vty 0 4
 login local
 transport input telnet
 privilege level 15
 no exec-timeout
exit
end
write memory
```

## Ping al Forti `192.168.50.99` = 0%

Es **frecuente**: el Forti no responde ICMP en la interfaz LAN o el switch aún no tiene ARP del gateway.

Comprobar en el switch:

```text
show arp
show ip route
```

Desde un **PC en 192.168.50.0/24** (mejor que solo desde el switch):

```powershell
ping 192.168.50.10
ping 192.168.50.99
telnet 192.168.50.10
```

Si el PC alcanza `.10` por Telnet, Ansible funcionará aunque el switch no haga ping al Forti.

## Uplink

`GigabitEthernet0/1` **up** → suele ser enlace al Forti. Los `Fa0/x` down hasta conectar PCs.

## Ansible (PC en campus)

```powershell
cd automation\ansible
ansible-galaxy collection install -r requirements.yml
$env:CISCO_LAN5_HOST="192.168.50.10"
$env:CISCO_SSH_USER="fortilink"
$env:CISCO_SSH_PASSWORD="<tu_clave>"
ansible-playbook -i inventory/hosts.yml playbooks/ios_facts.yml
```

## Último intento SSH (opcional)

Solo si quieres probar otra sintaxis en `#`:

```text
crypto key generate rsa general-keys modulus 1024
```

Si sigue `Invalid input`, quedarse en **Telnet** (documentado en informe Eval 3).

## Panel Cisco desde AWS (sin VPN a lan5)

El backend EC2 **no** enruta a `192.168.50.0/24`. El acceso por defecto es **salto SSH al FortiGate** y desde la CLI `execute telnet 192.168.50.10 23`.

| Variable | Uso |
|----------|-----|
| `CISCO_TRANSPORT=forti_ssh` | Modo nube (default en `.env.aws.example`) |
| `CISCO_TRANSPORT=direct` | Telnet directo (PC en campus o VPN) |
| `FORTIGATE_SSH_HOST` | Hostname/IP del Forti (sin `:8443`) |
| `FORTIGATE_USERNAME` / `FORTIGATE_PASSWORD` | Admin SSH (CLI) |
| `CISCO_*` | Credenciales Telnet del switch |

Requisitos en el Forti:

1. **SSH** habilitado en la interfaz alcanzable desde Internet (p. ej. `wan1` → `allowaccess` incluye `ssh`).
2. **Política** que permita `34.231.132.86` (IP pública backend) → Forti puerto **22/TCP** (o trusted hosts en admin).
3. El Forti debe poder abrir Telnet a `192.168.50.10` (ya funciona desde CLI en campus).

Prueba en el EC2:

```bash
cd FortiLink-Dash-Backend
pip install paramiko
python scripts/test_cisco_forti_jump.py
```

API: `GET /api/cisco/health` devuelve `transport` y `fortiJump`. `GET /api/cisco/interfaces` incluye `lanClients` (PCs en Fa*, uplink Gi0/1).

**UI producción:** http://32.192.129.186:3000/dashboard/cisco (validado 2026-06-11).

En FortiGate `/dashboard`, **lan5** muestra solo el switch (no duplica PCs del 2960) — ver `app/forti_lan_clients.py`.

Detalle salto AWS: `docs/CISCO_AWS_FORTI_JUMP.md`. Si un script Forti dejó sin GUI: `docs/FORTI_ADMIN_RECOVERY.md`.
