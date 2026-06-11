# Evaluación 3 — Automatización y NETCONF

## Inventario físico (documentado)

| Elemento | Valor |
|----------|--------|
| Modelo | Cisco Catalyst **2960** Series |
| Puerto Forti | **lan5** |
| Subred | `192.168.50.0/24` (Forti `192.168.50.99/24`) |
| IOS (monitor Forti) | `12.2(35)SE5` |
| MAC (device-monitor) | `00:22:91:d8:83:89` |
| IP gestión | `192.168.50.10` — usuario `fortilink` (Telnet :23; SSH no disponible en este IOS) |
| Doc setup | `docs/CISCO_2960_LAN5_SETUP.md` |

| Panel | Qué muestra |
|-------|-------------|
| **FortiGate** `/dashboard` | Switch downstream en **lan5** (`directLanClients`) |
| **Cisco** `/dashboard/cisco` | Puertos + PCs en Fa* (`lanClients`) — **online desde AWS** (2026-06-11) |
| **SOC alertas** `/dashboard/soc/alerts` | Reglas V2/V5, reconocer/bloquear; popup emergencia 24/7 en layout dashboard (Sprint 7) |

## Entregables en repo

| Carpeta | Contenido |
|---------|-----------|
| `automation/ansible/` | Inventario `cisco_lan5`, playbook `ios_facts.yml` (facts + `show vlan brief`) |
| `automation/pyats/` | `testbed.yaml`, `test_connectivity.py` |
| `docs/documentacion-tecnica/` | Informe Partes I–III (base PDF entrega) |
| `docs/EVAL3_INFORME_EXPORT.md` | Checklist capturas + exportar PDF |
| `docs/SECURITY_ALERTS_E2E_AWS.md` | Prueba E2E alertas §9 en AWS |

## Ejecución (desde PC en campus)

```bash
cd automation/ansible
ansible-galaxy collection install -r requirements.yml
export CISCO_LAN5_HOST=<IP_2960> CISCO_SSH_USER=admin
ansible-playbook -i inventory/hosts.yml playbooks/ios_facts.yml --ask-pass
```

Capturas para informe: salida de facts, VLAN y pantalla FortiLink con cliente `Switch`.

## Plan NETCONF (rúbrica)

| Opción | Viabilidad en este proyecto |
|--------|----------------------------|
| NETCONF nativo en **2960 IOS 12.2** | **No** — sin servidor NETCONF estándar en este modelo/versión |
| **Alternativa A** | Automatización **SSH** (Ansible `cisco.ios` + pyATS) — **implementada** |
| **Alternativa B** | Laboratorio **IOS-XE** en Cisco CML / Packet Tracer NETCONF — documentar como extensión académica |
| **Alternativa C** | FortiGate API (ya en FortiLink Dash) + switch solo L2 por SSH |

**Justificación docente:** la evaluación cubre automatización de red; el 2960 del laboratorio se gestiona por CLI/SSH (práctica habitual en acceso). NETCONF se justifica como requisito de plataformas modernas (IOS-XE, NX-OS), no del hardware legacy conectado en lan5.

## Integración con FortiLink Dash

| Entregable | Estado |
|------------|--------|
| UI `/dashboard/cisco` + API `/api/cisco/*` | **Implementado** — salto SSH Forti desde EC2 |
| Ansible/pyATS desde campus | Repo listo; capturas para informe |
| Agente campus → API inventario | Opcional (no requerido con panel online) |

## PDF entrega final

1. Revisar `docs/documentacion-tecnica/`.
2. Exportar a PDF (VS Code, Pandoc o impresión navegador).
3. Anexar capturas Ansible/pyATS y foto topología lan5.
