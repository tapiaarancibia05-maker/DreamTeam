# Automatización — Evaluación 3 (Cisco lan5)

Red de gestión del **Catalyst 2960** SW-LAN5 en `192.168.50.0/24` (puerto Forti **lan5**, IP `192.168.50.10`).

**Panel web (AWS):** el backend alcanza el switch vía salto SSH al Forti (`CISCO_TRANSPORT=forti_ssh`) — ver `docs/CISCO_AWS_FORTI_JUMP.md`. Ansible/pyATS en esta carpeta se ejecutan **desde PC en campus** (misma subred o ruta).

## Requisitos

- PC en LAN con salida SSH al switch (misma VLAN o ruta).
- Python 3.10+ y Ansible 2.14+ (opcional pyATS).

```bash
pip install ansible
ansible-galaxy collection install -r ansible/requirements.yml
```

## Variables de entorno (no commitear contraseñas)

| Variable | Uso |
|----------|-----|
| `CISCO_LAN5_HOST` | IP gestión SSH del 2960 (actualizar en inventario) |
| `CISCO_SSH_USER` | Usuario SSH (ej. `admin`) |
| `CISCO_SSH_PASSWORD` | Contraseña o usar `--ask-pass` |

IP por defecto en inventario: `192.168.50.1` — **confirmar** en consola del switch (`show ip interface brief`).

Referencia FortiLink Dash: cliente `Switch`, IOS `12.2(35)SE5`, MAC `00:22:91:d8:83:89` (device-monitor).

## Ansible (Telnet en 2960 lan5)

Este switch usa **Telnet** (`group_vars/cisco_lan5.yml`), no SSH. Ver `docs/CISCO_2960_LAN5_SETUP.md`.

```bash
cd automation/ansible
export CISCO_LAN5_HOST=192.168.50.10
export CISCO_SSH_USER=fortilink
export CISCO_SSH_PASSWORD=<clave>
ansible-playbook -i inventory/hosts.yml playbooks/ios_facts.yml
```

## pyATS

```bash
cd automation/pyats
pip install pyats[full] genie
export CISCO_LAN5_HOST=192.168.50.1 CISCO_SSH_USER=admin CISCO_SSH_PASSWORD=***
python test_connectivity.py
```

## NETCONF

El **2960 (IOS 12.2)** no expone NETCONF útil. Ver `docs/EVALUACION3_AUTOMATION.md`.
