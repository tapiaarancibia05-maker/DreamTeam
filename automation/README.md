# Automatización — Evaluación 3 (Cisco lan5)

Red de gestión del **Catalyst 2960** en `192.168.50.0/24` (puerto Forti **lan5**). El backend AWS **no alcanza** esa subred sin VPN o PC/agente en campus.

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

## Ansible

```bash
cd automation/ansible
export CISCO_LAN5_HOST=192.168.50.1   # ajustar
export CISCO_SSH_USER=admin
ansible-playbook -i inventory/hosts.yml playbooks/ios_facts.yml --ask-pass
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
