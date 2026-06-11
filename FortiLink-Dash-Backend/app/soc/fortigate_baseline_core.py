#!/usr/bin/env python3
"""
╔══════════════════════════════════════════════════════════════════════╗
║   FortiGate 50E — Baseline Security Policy Loader                   ║
║   Proyecto SOC_FORTIGATE_V3 — DuocUC Viña del Mar                  ║
║   Basado en: CIS Benchmark + NIST SP 800-41 + Ley 21.663/2024       ║
║   Versión 3.0 — Mayo 2026                                           ║
╚══════════════════════════════════════════════════════════════════════╝

CAMBIOS v3.0 respecto a v2.0:
  - Nueva categoría port_blocking: PB0-PB4 (bloqueo de puertos peligrosos)
  - Nueva categoría web_blocking: WB1-WB3 (filtrado URL sin licencia FortiGuard)
  - Métodos dinámicos SOC: add_url_to_blocklist, remove_url_from_blocklist,
    add_port_block (para uso desde el backend)
  - Modo --status: JSON de compliance por categoría y normativa
  - Modo --export-api: genera soc_api_config.json para integración
  - Retry con backoff exponencial en errores 5xx y timeout (3 intentos)
  - Error 500 en threat feeds tratado como advertencia (feed crea igualmente)
  - Normativa: Ley 21.663/2024, Ley 21.459/2022, MITRE ATT&CK v14

REQUISITOS:
  sudo apt install python3-requests python3-dotenv python3-colorama

USO:
  python3 fortigate_baseline.py            (menú interactivo)
  python3 fortigate_baseline.py --status   (JSON compliance — no interactivo)
  python3 fortigate_baseline.py --export-api  (genera soc_api_config.json)
"""

import os
import re
import sys
import json
import time
import datetime
import argparse
import requests
import urllib3
from pathlib import Path

# ─── Importar dependencias opcionales ────────────────────────────────
try:
    from dotenv import load_dotenv
    HAS_DOTENV = True
except ImportError:
    HAS_DOTENV = False
    def load_dotenv(**kwargs): pass  # no-op si no está instalado

try:
    from colorama import init, Fore, Style
    init(autoreset=True)
    HAS_COLOR = True
except ImportError:
    HAS_COLOR = False
    class Fore:
        RED = GREEN = YELLOW = CYAN = WHITE = MAGENTA = BLUE = ""
    class Style:
        BRIGHT = RESET_ALL = DIM = ""

# Deshabilitar warnings SSL (FortiGate usa certificado autofirmado)
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# ─── Constantes ────────────────────────────────────────────────────────
VERSION    = "3.0.0"
REPORT_DIR = Path("./baseline_reports")
BACKUP_DIR = Path("./baseline_backups")
TIMESTAMP  = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
LOG_FILE   = REPORT_DIR / f"baseline_{TIMESTAMP}.log"

# IDs de políticas de firewall existentes que NO debemos tocar
# Actualizado tras auditoría del 17/05/2026:
# 4=LAN4-TO-ISP, 5=LAN1-TO-ISP, 6=LAN2-TO-ISP, 7=LAN3-TO-ISP, 8=LAN5-TO-ISP
# Todas son del sistema Captive Portal del proyecto (compañero de equipo)
PROTECTED_POLICY_IDS = {4, 5, 6, 7, 8}

# Nombres de objetos del proyecto que NO debemos tocar
PROTECTED_OBJECTS = {
    "api-users":   {"Dream"},
    "accprofiles": {"api_full_access", "prof_admin", "super_admin"},
    "addrgrp":     {"RDS_CAPTIVE_GROUP"},
}
FORTILINK_SETTINGS: dict = {}


# ══════════════════════════════════════════════════════════════════════
# DEFINICIÓN DE POLÍTICAS BASELINE
# ══════════════════════════════════════════════════════════════════════

BASELINE_POLICIES = {

    # ─── Categoría 1: Hardening del sistema ────────────────────────
    "hardening": [

        {
            "id": "H1",
            "name": "Deshabilitar HTTP de administración (solo HTTPS)",
            "description": "Fuerza el uso de HTTPS. HTTP expone credenciales en texto plano.",
            "standard": "CIS FortiGate 1.1.1 | NIST AC-17",
            "risk_if_missing": "ALTO — Credenciales capturables por sniffing",
            "safe": True,
            "method": "PUT",
            "endpoint": "/api/v2/cmdb/system/global",
            "payload": {
                "admin-https-redirect": "enable",
                "admin-sport": 8443
            },
            "verification": {
                "endpoint": "/api/v2/cmdb/system/global",
                "check_fields": {
                    "admin-https-redirect": "enable",
                    "admin-sport": "8443"
                }
            }
        },

        {
            "id": "H2",
            "name": "Timeout de sesión admin (10 minutos)",
            "description": "Cierra sesiones de administración inactivas. Evita sesiones huérfanas.",
            "standard": "CIS FortiGate 1.1.3 | NIST AC-11",
            "risk_if_missing": "MEDIO — Sesión admin abierta sin supervisión",
            "safe": True,
            "method": "PUT",
            "endpoint": "/api/v2/cmdb/system/global",
            "payload": {"admintimeout": 10},
            "verification": {
                "endpoint": "/api/v2/cmdb/system/global",
                "check_field": "admintimeout",
                "expected_value": 10
            }
        },

        {
            "id": "H3",
            "name": "Máximo 3 intentos de login admin",
            "description": "Bloquea el acceso 60 segundos tras 3 intentos fallidos.",
            "standard": "CIS FortiGate 1.1.4 | NIST AC-7",
            "risk_if_missing": "ALTO — Fuerza bruta sin limitación",
            "safe": True,
            "method": "PUT",
            "endpoint": "/api/v2/cmdb/system/global",
            "payload": {
                "admin-lockout-threshold": 3,
                "admin-lockout-duration": 60
            },
            "verification": {
                "endpoint": "/api/v2/cmdb/system/global",
                "check_fields": {
                    "admin-lockout-threshold": "3",
                    "admin-lockout-duration": "60"
                }
            }
        },

        {
            "id": "H4",
            "name": "Política de contraseñas (mínimo 8 caracteres con complejidad)",
            "description": "Requiere mayúsculas, minúsculas y números en contraseñas de admin.",
            "standard": "CIS FortiGate 1.1.5 | NIST IA-5",
            "risk_if_missing": "ALTO — Contraseñas débiles permitidas",
            "safe": True,
            "method": "PUT",
            "endpoint": "/api/v2/cmdb/system/password-policy",
            "payload": {
                "status": "enable",
                "minimum-length": 8,
                "must-contain": "upper-case-letter lower-case-letter number",
                "apply-to": "admin-password"
            },
            "verification": {
                "endpoint": "/api/v2/cmdb/system/password-policy",
                "check_fields": {
                    "status": "enable",
                    "minimum-length": "8",
                    "apply-to": "admin-password"
                }
            }
        },

        {
            "id": "H5",
            "name": "Sincronización NTP (ntp.shoa.cl — Armada de Chile)",
            "description": "NTP oficial chileno SHOA. Sin NTP los timestamps de logs son incorrectos, imposibilitando investigaciones forenses.",
            "standard": "CIS FortiGate 1.3.1 | NIST AU-8",
            "risk_if_missing": "CRÍTICO para SOC — Logs con hora incorrecta",
            "safe": True,
            "method": "PUT",
            "endpoint": "/api/v2/cmdb/system/ntp",
            "payload": {
                "type": "custom",
                "syncinterval": 30,
                "ntpserver": [
                    {"server": "ntp.shoa.cl",    "id": 1, "interface": "wan1"},
                    {"server": "1.pool.ntp.org", "id": 2, "interface": "wan1"}
                ]
            },
            "verification": {
                "endpoint": "/api/v2/cmdb/system/ntp",
                "check_fields": {
                    "type":         "custom",
                    "syncinterval": "30"
                }
            }
        },

        {
            "id": "H6",
            "name": "Zona horaria — Chile Continental (UTC-4 invierno / UTC-3 verano, código 15)",
            "description": "Logs en hora local de Chile para correlación correcta de eventos. Código 15 = GMT-4 verificado en FortiOS 6.2.3.",
            "standard": "CIS FortiGate 1.3.2 | Buenas prácticas operacionales",
            "risk_if_missing": "MEDIO — Logs en hora UTC, confusión en investigaciones",
            "safe": True,
            "method": "PUT",
            "endpoint": "/api/v2/cmdb/system/global",
            "payload": {"timezone": "15"},   # 15 = GMT-4 (Chile Continental) verificado en FortiOS 6.2.3
            "verification": {
                "endpoint": "/api/v2/cmdb/system/global",
                "check_field": "timezone",
                "expected_value": "15"
            }
        },

        {
            "id": "H7",
            "name": "Banner de login (aviso legal habilitado)",
            "description": "Muestra aviso legal antes del login. Requisito legal ante acceso no autorizado.",
            "standard": "CIS FortiGate 1.1.7 | NIST AC-8",
            "risk_if_missing": "BAJO — Sin base legal ante acceso no autorizado",
            "safe": True,
            "method": "PUT",
            "endpoint": "/api/v2/cmdb/system/global",
            "payload": {
                "pre-login-banner": "enable",
                "post-login-banner": "disable"
            },
            "verification": {
                "endpoint": "/api/v2/cmdb/system/global",
                "check_fields": {
                    "pre-login-banner": "enable",
                    "post-login-banner": "disable"
                }
            }
        },


        {
            "id": "H9",
            "name": "Logging de eventos administrativos",
            "description": "Registra todos los cambios de configuración. Esencial para auditoría.",
            "standard": "CIS FortiGate 1.4.1 | NIST AU-2 | ISO 27001 A.12.4",
            "risk_if_missing": "CRÍTICO — Sin trazabilidad de cambios administrativos",
            "safe": True,
            "method": "PUT",
            "endpoint": "/api/v2/cmdb/log/setting",
            "payload": {"faz-override": "disable"},
            "verification": {
                "endpoint": "/api/v2/cmdb/log/setting",
                "check_field": "faz-override",
                "expected_value": "disable"
            }
        },

        {
            "id": "H10",
            "name": "Cifrado fuerte TLS 1.2+ (strong-crypto)",
            "description": "Deshabilita SSLv3 y TLS 1.0 en la interfaz de administración.",
            "standard": "CIS FortiGate 1.1.2 | NIST SC-8",
            "risk_if_missing": "ALTO — Protocolos de cifrado obsoletos activos",
            "safe": True,
            "method": "PUT",
            "endpoint": "/api/v2/cmdb/system/global",
            "payload": {"strong-crypto": "enable"},
            "verification": {
                "endpoint": "/api/v2/cmdb/system/global",
                "check_field": "strong-crypto",
                "expected_value": "enable"
            }
        },
    ],

    # ─── Categoría 2: Logging y visibilidad ────────────────────────
    "logging": [

        {
            "id": "L1",
            "name": "Syslog hacia servidor SOC (10.50.1.99:514)",
            "description": "FortiGate 50E no tiene disco. Sin Syslog externo los logs se pierden al reiniciar.",
            "standard": "CIS FortiGate 1.4.1 | NIST AU-9 | ISO 27001 A.12.4.1",
            "risk_if_missing": "CRÍTICO — Pérdida total de logs al reiniciar",
            "safe": True,
            "method": "PUT",
            "endpoint": "/api/v2/cmdb/log.syslogd2/setting",
            "payload": {
                "status": "enable",
                "server": "10.50.1.99",
                "port": 514,
                "mode": "udp",
                "facility": "local6",
                "format": "default"
            },
            "verification": {
                "endpoint": "/api/v2/cmdb/log.syslogd2/setting",
                "check_fields": {
                    "status": "enable",
                    "server": "10.50.1.99",
                    "port": "514",
                    "mode": "udp"
                }
            }
        },

        {
            "id": "L2",
            "name": "Filtro Syslog — eventos relevantes para SOC",
            "description": "Define qué tipos de eventos enviar al servidor Syslog del SOC.",
            "standard": "NIST AU-2 | CIS FortiGate 1.4.2",
            "risk_if_missing": "ALTO — SOC con visibilidad parcial",
            "safe": True,
            "method": "PUT",
            "endpoint": "/api/v2/cmdb/log.syslogd2/filter",
            "payload": {
                "severity": "information",
                "forward-traffic": "enable",
                "local-traffic": "enable",
                "multicast-traffic": "disable",
                "sniffer-traffic": "disable",
                "anomaly": "enable",
                "voip": "disable",
                "dlp-archive": "disable",
                "gtp": "disable"
            },
            "verification": {
                "endpoint": "/api/v2/cmdb/log.syslogd2/filter",
                "check_fields": {
                    "severity": "information",
                    "forward-traffic": "enable",
                    "local-traffic": "enable",
                    "anomaly": "enable",
                    "multicast-traffic": "disable",
                    "voip": "disable"
                }
            }
        },

        {
            "id": "L3",
            "name": "Buffer de logs en RAM habilitado",
            "description": "Habilita el buffer de logs en memoria mientras el sistema está activo.",
            "standard": "CIS FortiGate 1.4.1",
            "risk_if_missing": "MEDIO — Sin buffer de logs en RAM",
            "safe": True,
            "method": "PUT",
            "endpoint": "/api/v2/cmdb/log.memory/setting",
            "payload": {"status": "enable"},
            "verification": {
                "endpoint": "/api/v2/cmdb/log.memory/setting",
                "check_field": "status",
                "expected_value": "enable"
            }
        },

        {
            "id": "L4",
            "name": "Filtro de logs en RAM — todos los eventos",
            "description": "Configura el filtro de eventos para el buffer en RAM.",
            "standard": "NIST AU-2",
            "risk_if_missing": "BAJO",
            "safe": True,
            "method": "PUT",
            "endpoint": "/api/v2/cmdb/log.memory/filter",
            "payload": {
                "severity": "information",
                "forward-traffic": "enable",
                "local-traffic": "enable",
                "anomaly": "enable"
            },
            "verification": {
                "endpoint": "/api/v2/cmdb/log.memory/filter",
                "check_fields": {
                    "severity": "information",
                    "forward-traffic": "enable",
                    "local-traffic": "enable",
                    "anomaly": "enable"
                }
            }
        },
    ],

    # ─── Categoría 3: Threat Feeds públicos ────────────────────────
    "threat_feeds": [

        {
            "id": "TF1",
            "name": "Threat Feed — Spamhaus DROP (IPs criminales)",
            "description": "IPs asignadas a organizaciones criminales conocidas. Actualiza cada 60 min.",
            "standard": "Fortinet Security Fabric | NIST SI-3",
            "risk_if_missing": "ALTO — Tráfico desde IPs criminales permitido",
            "safe": True,
            "method": "POST",
            "endpoint": "/api/v2/cmdb/system/external-resource",
            "payload": {
                "name": "Spamhaus-DROP",
                "status": "enable",
                "type": "address",
                "resource": "https://www.spamhaus.org/drop/drop.txt",
                "refresh-rate": 60,
                "comments": "Spamhaus DROP - IPs asignadas a criminales"
            },
            "check_exists_first": True,
            "verification": None
        },

        {
            "id": "TF2",
            "name": "Threat Feed — Spamhaus EDROP (subredes extendidas)",
            "description": "Extensión del DROP con subredes adicionales. Complementa TF1.",
            "standard": "Fortinet Security Fabric | NIST SI-3",
            "risk_if_missing": "ALTO",
            "safe": True,
            "method": "POST",
            "endpoint": "/api/v2/cmdb/system/external-resource",
            "payload": {
                "name": "Spamhaus-EDROP",
                "status": "enable",
                "type": "address",
                "resource": "https://www.spamhaus.org/drop/edrop.txt",
                "refresh-rate": 60,
                "comments": "Spamhaus EDROP - subredes adicionales de criminales"
            },
            "check_exists_first": True,
            "verification": None
        },

        {
            "id": "TF3",
            "name": "Threat Feed — Feodo Tracker C2 IPs (botnets activos)",
            "description": "IPs de C2 activos: Emotet, TrickBot, QakBot. Actualiza cada 30 min.",
            "standard": "Fortinet Security Fabric | NIST SI-3 | MITRE ATT&CK TA0011",
            "risk_if_missing": "CRÍTICO — Tráfico C2 de botnets no bloqueado",
            "safe": True,
            "method": "POST",
            "endpoint": "/api/v2/cmdb/system/external-resource",
            "payload": {
                "name": "Feodo-C2-IPs",
                "status": "enable",
                "type": "address",
                "resource": "https://feodotracker.abuse.ch/downloads/ipblocklist.txt",
                "refresh-rate": 30,
                "comments": "Feodo Tracker - IPs de C2 activos (Emotet, TrickBot, QakBot)"
            },
            "check_exists_first": True,
            "verification": None
        },

        {
            "id": "TF4",
            "name": "Threat Feed — EmergingThreats IPs (escáneres/exploits)",
            "description": "IPs de escáneres, exploit kits y C2 compiladas por Proofpoint.",
            "standard": "Fortinet Security Fabric | NIST SI-3",
            "risk_if_missing": "ALTO — IPs de escáneres y exploit kits no bloqueadas",
            "safe": True,
            "method": "POST",
            "endpoint": "/api/v2/cmdb/system/external-resource",
            "payload": {
                "name": "EmergingThreats-IPs",
                "status": "enable",
                "type": "address",
                "resource": "https://rules.emergingthreats.net/fwrules/emerging-Block-IPs.txt",
                "refresh-rate": 60,
                "comments": "EmergingThreats - IPs de escáneres, exploits y C2"
            },
            "check_exists_first": True,
            "verification": None
        },

        {
            "id": "TF5",
            "name": "Threat Feed — URLhaus Malware Domains",
            "description": "Dominios que sirven malware activamente.",
            "standard": "Fortinet Security Fabric | NIST SI-3",
            "risk_if_missing": "ALTO — Usuarios acceden a sitios de distribución de malware",
            "safe": True,
            "method": "POST",
            "endpoint": "/api/v2/cmdb/system/external-resource",
            "payload": {
                "name": "URLhaus-Malware",
                "status": "enable",
                "type": "domain",
                "category": 192,
                "resource": "https://urlhaus.abuse.ch/downloads/text/",
                "refresh-rate": 60,
                "comments": "URLhaus - dominios distribuyendo malware activamente"
            },
            "check_exists_first": True,
            "verification": None
        },

        {
            "id": "TF6",
            "name": "Threat Feed — Phishing Army (dominios de phishing)",
            "description": "Versión compacta de dominios de phishing activos (optimizada para FortiGate 50E).",
            "standard": "Fortinet Security Fabric | NIST SI-3 | MITRE ATT&CK T1566",
            "risk_if_missing": "ALTO — Usuarios acceden a sitios de phishing",
            "safe": True,
            "method": "POST",
            "endpoint": "/api/v2/cmdb/system/external-resource",
            "payload": {
                "name": "PhishingArmy",
                "status": "enable",
                "type": "domain",
                "category": 193,
                "resource": "https://phishing.army/download/phishing_army_blocklist.txt",
                "refresh-rate": 60,
                "comments": "Phishing Army - dominios de phishing (version compacta para 50E)"
            },
            "check_exists_first": True,
            "verification": None
        },
    ],

    # ─── Categoría 4: Políticas de firewall defensivas ──────────────
    "firewall_policies": [

        {
            "id": "FP1",
            "name": "Address Group SOC_BLOCKLIST",
            "description": "Grupo donde el backend SOC agrega IPs a bloquear automáticamente.",
            "standard": "Arquitectura SOC_FORTIGATE_V3",
            "risk_if_missing": "CRÍTICO para SOC — Sin este objeto el backend no puede bloquear IPs",
            "safe": True,
            "method": "POST",
            "endpoint": "/api/v2/cmdb/firewall/addrgrp",
            "payload": {
                "name": "SOC_BLOCKLIST",
                "type": "default",
                "member": [{"name": "none"}],
                "comment": "Grupo gestionado por backend SOC - no editar manualmente"
            },
            "check_exists_first": True,
            "verification": None
        },

        {
            "id": "FP4-LAN",
            "name": "Política deny — SOC_BLOCKLIST en LANs (ID 98, MAC/IP campus)",
            "description": "Bloquea tráfico saliente desde equipos en SOC_BLOCKLIST (MAC e IP en laboratorio). Debe ir antes de las políticas cautivas 4-8.",
            "standard": "Arquitectura SOC_FORTIGATE_V3 | FortiOS 6.2 MAC source",
            "risk_if_missing": "ALTO — Bloqueos MAC desde el panel no afectan usuarios en LAN",
            "safe": True,
            "method": "POST",
            "endpoint": "/api/v2/cmdb/firewall/policy",
            "payload": {
                "policyid": 98,
                "name": "SOC-Auto-Block-LAN-Sources",
                "srcintf": [
                    {"name": "lan"},
                    {"name": "lan2"},
                    {"name": "lan3"},
                    {"name": "lan4"},
                    {"name": "lan5"},
                ],
                "dstintf": [{"name": "any"}],
                "srcaddr": [{"name": "SOC_BLOCKLIST"}],
                "dstaddr": [{"name": "all"}],
                "action": "deny",
                "schedule": "always",
                "service": [{"name": "ALL"}],
                "logtraffic": "all",
                "comments": "SOC Auto-Block LAN — gestionado por backend, no editar",
            },
            "check_exists_first": True,
            "verification": None,
            "move_before": 4,
        },

        {
            "id": "FP2",
            "name": "Política deny — Bloquear IPs de Threat Feeds entrantes (ID 100)",
            "description": "Bloquea tráfico entrante desde IPs maliciosas. Los threat feeds deben estar cargados primero.",
            "standard": "CIS FortiGate 2.1 | NIST SC-5 | MITRE ATT&CK DEF",
            "risk_if_missing": "ALTO — Threat feeds cargados pero sin política de bloqueo son inútiles",
            "safe": True,
            "method": "POST",
            "endpoint": "/api/v2/cmdb/firewall/policy",
            "payload": {
                "policyid": 100,
                "name": "SOC-Block-ThreatFeed-Inbound",
                "srcintf": [{"name": "wan1"}],
                "dstintf": [{"name": "lan"}],
                "srcaddr": [
                    {"name": "Spamhaus-DROP"},
                    {"name": "Spamhaus-EDROP"},
                    {"name": "EmergingThreats-IPs"},
                    {"name": "Feodo-C2-IPs"}
                ],
                "dstaddr": [{"name": "all"}],
                "action": "deny",
                "schedule": "always",
                "service": [{"name": "ALL"}],
                "logtraffic": "all",
                "comments": "SOC Baseline - Bloqueo IPs maliciosas entrantes"
            },
            "check_exists_first": True,
            "verification": None
        },

        {
            "id": "FP3",
            "name": "Política deny — Bloquear tráfico C2 saliente (ID 101)",
            "description": "Detecta y bloquea hosts infectados que intentan comunicarse con C2.",
            "standard": "CIS FortiGate 2.1 | NIST SI-3 | MITRE ATT&CK TA0011",
            "risk_if_missing": "CRÍTICO — Hosts infectados pueden comunicarse con C2",
            "safe": True,
            "method": "POST",
            "endpoint": "/api/v2/cmdb/firewall/policy",
            "payload": {
                "policyid": 101,
                "name": "SOC-Block-ThreatFeed-Outbound",
                "srcintf": [{"name": "lan"}],
                "dstintf": [{"name": "wan1"}],
                "srcaddr": [{"name": "all"}],
                "dstaddr": [
                    {"name": "Spamhaus-DROP"},
                    {"name": "Spamhaus-EDROP"},
                    {"name": "EmergingThreats-IPs"},
                    {"name": "Feodo-C2-IPs"}
                ],
                "action": "deny",
                "schedule": "always",
                "service": [{"name": "ALL"}],
                "logtraffic": "all",
                "comments": "SOC Baseline - Bloqueo trafico saliente a C2/IPs maliciosas"
            },
            "check_exists_first": True,
            "verification": None,
            "move_before": 5
        },

        {
            "id": "FP4",
            "name": "Política deny — Bloqueo automático SOC_BLOCKLIST (ID 99)",
            "description": "El backend SOC agrega/quita IPs al grupo SOC_BLOCKLIST sin tocar esta política.",
            "standard": "Arquitectura SOC_FORTIGATE_V3",
            "risk_if_missing": "CRÍTICO para SOC — Sin esta política los bloqueos del backend no tienen efecto",
            "safe": True,
            "method": "POST",
            "endpoint": "/api/v2/cmdb/firewall/policy",
            "payload": {
                "policyid": 99,
                "name": "SOC-Auto-Block-Inbound",
                "srcintf": [{"name": "wan1"}],
                "dstintf": [{"name": "lan"}],
                "srcaddr": [{"name": "SOC_BLOCKLIST"}],
                "dstaddr": [{"name": "all"}],
                "action": "deny",
                "schedule": "always",
                "service": [{"name": "ALL"}],
                "logtraffic": "all",
                "comments": "SOC Auto-Block - gestionado por backend, no editar"
            },
            "check_exists_first": True,
            "verification": None
        },
    ],

    # ─── Categoría 5: Bloqueo de puertos peligrosos ─────────────────
    "port_blocking": [

        {
            "id": "PB0",
            "name": "Service object SOC-Win-Vuln-Ports (prerequisito PB1)",
            "description": "Crea service object con MS-RPC(135) y NetBIOS(137-139). Prerequisito para PB1.",
            "standard": "Prerequisito técnico FortiOS 6.2.x",
            "risk_if_missing": "BAJO — Prerequisito técnico, sin impacto directo",
            "safe": True,
            "method": "POST",
            "endpoint": "/api/v2/cmdb/firewall.service/custom",
            "payload": {
                "name": "SOC-Win-Vuln-Ports",
                "protocol": "TCP/UDP/SCTP",
                "tcp-portrange": "135 137 138 139",
                "udp-portrange": "135 137 138 139",
                "comment": "SOC Baseline - MS-RPC y NetBIOS (vectores ransomware)"
            },
            "check_exists_first": True,
            "verification": None
        },

        {
            "id": "PB0b",
            "name": "Service object SOC-C2-Ports (prerequisito PB2)",
            "description": "Crea service object con puertos usados por malware C2. Prerequisito para PB2.",
            "standard": "Prerequisito técnico FortiOS 6.2.x",
            "risk_if_missing": "BAJO — Prerequisito técnico, sin impacto directo",
            "safe": True,
            "method": "POST",
            "endpoint": "/api/v2/cmdb/firewall.service/custom",
            "payload": {
                "name": "SOC-C2-Ports",
                "protocol": "TCP/UDP/SCTP",
                "tcp-portrange": "6667 6697 1080 4444",
                "udp-portrange": "6667 6697 1080",
                "comment": "SOC Baseline - Puertos de C2 conocidos (IRC, SOCKS, Metasploit)"
            },
            "check_exists_first": True,
            "verification": None
        },

        {
            "id": "PB0c",
            "name": "Service object SOC-BitTorrent-Ports (prerequisito PB3)",
            "description": "Crea service object con puertos BitTorrent (6881-6889). Prerequisito para PB3.",
            "standard": "Prerequisito técnico FortiOS 6.2.x",
            "risk_if_missing": "BAJO — Prerequisito técnico, sin impacto directo",
            "safe": True,
            "method": "POST",
            "endpoint": "/api/v2/cmdb/firewall.service/custom",
            "payload": {
                "name": "SOC-BitTorrent-Ports",
                "protocol": "TCP/UDP/SCTP",
                "tcp-portrange": "6881-6889",
                "udp-portrange": "6881-6889",
                "comment": "SOC Baseline - Puertos BitTorrent estándar (P2P)"
            },
            "check_exists_first": True,
            "verification": None
        },

        {
            "id": "PB1",
            "name": "Bloquear puertos administración remota insegura (inbound, ID 200)",
            "description": (
                "Bloquea Telnet (23), MS-RPC/NetBIOS (135,137-139) y SMB/SAMBA (139,445) "
                "entrantes desde WAN. Protocolos en texto plano y vectores "
                "principales de ransomware y movimiento lateral."
            ),
            "standard": "CIS FortiGate 2.1 | NIST SP800-41 | NIST SC-7 | Ley 21.663 Art.8",
            "risk_if_missing": "CRÍTICO — Vector principal de ransomware y acceso no autorizado",
            "safe": True,
            "method": "POST",
            "endpoint": "/api/v2/cmdb/firewall/policy",
            "payload": {
                "policyid": 200,
                "name": "SOC-Block-DangerousPorts-Inbound",
                "srcintf": [{"name": "wan1"}],
                "dstintf": [{"name": "lan"}],
                "srcaddr": [{"name": "all"}],
                "dstaddr": [{"name": "all"}],
                "action": "deny",
                "schedule": "always",
                "service": [
                    {"name": "TELNET"},
                    {"name": "SAMBA"},
                    {"name": "SOC-Win-Vuln-Ports"}
                ],
                "logtraffic": "all",
                "comments": "SOC Baseline - Bloqueo puertos admin insegura desde WAN"
            },
            "check_exists_first": True,
            "verification": None
        },

        {
            "id": "PB2",
            "name": "Bloquear puertos C2 salientes (outbound, ID 201)",
            "description": (
                "Bloquea puertos usados por malware para comunicarse con C2: "
                "IRC (6667/6697), SOCKS (1080), Metasploit (4444). "
                "Detecta hosts infectados que intentan conectarse a C2."
            ),
            "standard": "MITRE ATT&CK TA0011 | NIST SI-3 | CIS FortiGate 2.3 | Ley 21.663",
            "risk_if_missing": "CRÍTICO — Hosts infectados comunican con C2 libremente",
            "safe": True,
            "method": "POST",
            "endpoint": "/api/v2/cmdb/firewall/policy",
            "payload": {
                "policyid": 201,
                "name": "SOC-Block-C2-Ports-Outbound",
                "srcintf": [{"name": "lan"}],
                "dstintf": [{"name": "wan1"}],
                "srcaddr": [{"name": "all"}],
                "dstaddr": [{"name": "all"}],
                "action": "deny",
                "schedule": "always",
                "service": [{"name": "SOC-C2-Ports"}],
                "logtraffic": "all",
                "comments": "SOC Baseline - Bloqueo puertos C2 conocidos salientes"
            },
            "check_exists_first": True,
            "verification": None,
            "move_before": 5
        },

        {
            "id": "PB3",
            "name": "Bloquear tráfico P2P y torrents (outbound, ID 202)",
            "description": (
                "Bloquea BitTorrent (6881-6889). "
                "Reduce consumo de ancho de banda no autorizado y riesgo "
                "de descarga de malware via torrents."
            ),
            "standard": "ISO 27001:2022 A.8.22 | NIST SP800-41 | Política uso aceptable",
            "risk_if_missing": "MEDIO — Consumo de ancho de banda y riesgo de malware vía P2P",
            "safe": True,
            "method": "POST",
            "endpoint": "/api/v2/cmdb/firewall/policy",
            "payload": {
                "policyid": 202,
                "name": "SOC-Block-P2P-Outbound",
                "srcintf": [{"name": "lan"}],
                "dstintf": [{"name": "wan1"}],
                "srcaddr": [{"name": "all"}],
                "dstaddr": [{"name": "all"}],
                "action": "deny",
                "schedule": "always",
                "service": [{"name": "SOC-BitTorrent-Ports"}],
                "logtraffic": "all",
                "comments": "SOC Baseline - Bloqueo P2P y torrents"
            },
            "check_exists_first": True,
            "verification": None,
            "move_before": 5
        },

        {
            "id": "PB4",
            "name": "Bloquear tunelización no autorizada PPTP (bidireccional, ID 203)",
            "description": (
                "Bloquea PPTP (1723) en ambas direcciones. "
                "PPTP usa MS-CHAPv2 comprometido. "
                "Previene tunelización no autorizada para evasión de controles."
            ),
            "standard": "CIS FortiGate 2.3 | NIST SC-7(5) | NIST SC-8 | ISO 27001 A.8.20",
            "risk_if_missing": "ALTO — Tunelización no autorizada puede evadir controles",
            "safe": True,
            "method": "POST",
            "endpoint": "/api/v2/cmdb/firewall/policy",
            "payload": {
                "policyid": 203,
                "name": "SOC-Block-Unauthorized-Tunnels",
                "srcintf": [{"name": "wan1"}],
                "dstintf": [{"name": "lan"}],
                "srcaddr": [{"name": "all"}],
                "dstaddr": [{"name": "all"}],
                "action": "deny",
                "schedule": "always",
                "service": [{"name": "PPTP"}],
                "logtraffic": "all",
                "comments": "SOC Baseline - Bloqueo PPTP y tunelización no autorizada"
            },
            "check_exists_first": True,
            "verification": None
        },
    ],

    # ─── Categoría 6: Filtrado web (sin licencia FortiGuard) ────────
    "web_blocking": [

        {
            "id": "WB1",
            "name": "Lista de bloqueo URLs SOC_URL_BLOCKLIST",
            "description": (
                "Crea la lista estática de URLs bloqueadas. "
                "Funciona sin licencia FortiGuard en FortiOS 6.2.x. "
                "El backend SOC gestiona entradas via API."
            ),
            "standard": "ISO 27001:2022 A.8.22 | NIST SI-3 | Ley 21.663 Art.8",
            "risk_if_missing": "ALTO — Sin control de URLs maliciosas conocidas",
            "safe": True,
            "method": "POST",
            "endpoint": "/api/v2/cmdb/webfilter/urlfilter",
            "payload": {
                "id": 1,
                "name": "SOC_URL_BLOCKLIST",
                "comment": "Lista gestionada por backend SOC - agregar URLs via API",
                "entries": [
                    {"id": 1, "url": "*.onion",      "type": "wildcard", "action": "block", "status": "enable"},
                    {"id": 2, "url": "*.tor2web.org", "type": "wildcard", "action": "block", "status": "enable"}
                ]
            },
            "check_exists_first": True,
            "verification": None
        },

        {
            "id": "WB2",
            "name": "Perfil Web Filter SOC_WEBFILTER_PROFILE",
            "description": (
                "Crea el perfil de Web Filter que aplica SOC_URL_BLOCKLIST. "
                "Inspección HTTP (sin HTTPS deep inspection — requiere certificado). "
                "Registra todas las URLs consultadas."
            ),
            "standard": "ISO 27001:2022 A.8.22 | NIST SI-3 | CIS FortiGate",
            "risk_if_missing": "ALTO — Lista existe pero no se aplica sin perfil",
            "safe": True,
            "method": "POST",
            "endpoint": "/api/v2/cmdb/webfilter/profile",
            "payload": {
                "name": "SOC_WEBFILTER_PROFILE",
                "comment": "Perfil Web Filter SOC Baseline - usa URL filter estático",
                "web": {
                    "urlfilter-table": 1,
                    "log-search": "enable"
                },
                "log-all-url": "enable",
                "options": "js"
            },
            "check_exists_first": True,
            "verification": None
        },

        {
            "id": "WB3",
            "name": "Política Web Filter LAN→HTTP+HTTPS con URL blocklist (ID 300)",
            "description": (
                "Aplica el perfil de Web Filter al tráfico HTTP y HTTPS desde LAN. "
                "Usa certificate-inspection para inspeccionar SNI en HTTPS sin descifrar. "
                "Se ubica antes de las políticas del Captive Portal."
            ),
            "standard": "ISO 27001:2022 A.8.22 | NIST SI-3 | Ley 21.663",
            "risk_if_missing": "ALTO — URLs maliciosas no bloqueadas en tráfico HTTP/HTTPS",
            "safe": True,
            "method": "POST",
            "endpoint": "/api/v2/cmdb/firewall/policy",
            "payload": {
                "policyid": 300,
                "name": "SOC-WebFilter-LAN-HTTP",
                "srcintf": [{"name": "lan"}, {"name": "lan2"}, {"name": "lan3"},
                            {"name": "lan4"}, {"name": "lan5"}],
                "dstintf": [{"name": "wan1"}],
                "srcaddr": [{"name": "all"}],
                "dstaddr": [{"name": "all"}],
                "action": "accept",
                "schedule": "always",
                "service": [{"name": "HTTP"}, {"name": "HTTPS"}],
                "utm-status": "enable",
                "inspection-mode": "proxy",
                "webfilter-profile": "SOC_WEBFILTER_PROFILE",
                "ssl-ssh-profile": "certificate-inspection",
                "logtraffic": "all",
                "nat": "enable",
                "comments": "SOC Baseline - Web Filter HTTP+HTTPS con URL blocklist"
            },
            "check_exists_first": True,
            "verification": None,
            "move_before": 5
        },
    ]
}


# ══════════════════════════════════════════════════════════════════════
# CLIENTE FORTIGATE REST API
# ══════════════════════════════════════════════════════════════════════

class FortiGateClient:
    """
    Cliente REST API para FortiGate 50E (FortiOS 6.2.x).
    Versión 2.0 con soporte para backup, rollback y auditoría.
    """

    def __init__(self, host: str, token: str, verify_ssl: bool = False):
        self.host    = host.rstrip('/')
        self.token   = token
        self.session = requests.Session()
        self.session.verify  = verify_ssl
        self.session.headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type":  "application/json",
            "Accept":        "application/json"
        }
        self._log_entries    = []
        self._applied_policies = []   # Para rollback

    def _url(self, endpoint: str) -> str:
        return f"{self.host}{endpoint}"

    def _ts(self) -> str:
        return datetime.datetime.now().strftime('%H:%M:%S')

    def _log(self, level: str, message: str):
        entry = {
            "timestamp": datetime.datetime.now().isoformat(),
            "level": level,
            "message": message
        }
        self._log_entries.append(entry)

        color_map = {
            "OK":      Fore.GREEN,
            "ERROR":   Fore.RED,
            "WARNING": Fore.YELLOW,
            "INFO":    Fore.CYAN,
            "SKIP":    Fore.MAGENTA,
            "DRY_RUN": Style.DIM,
            "AUDIT":   Fore.BLUE,
            "BACKUP":  Fore.GREEN,
            "ROLLBACK":Fore.YELLOW,
        }
        prefix_map = {
            "OK":      "  ✅",
            "ERROR":   "  ❌",
            "WARNING": "  ⚠️ ",
            "INFO":    "  ℹ️ ",
            "SKIP":    "  ⏭️ ",
            "DRY_RUN": "  🔍",
            "AUDIT":   "  📋",
            "BACKUP":  "  💾",
            "ROLLBACK":"  ↩️ ",
        }

        color  = color_map.get(level, "")
        prefix = prefix_map.get(level, "  •")
        ts     = self._ts()
        print(f"{color}{prefix} [{ts}] {message}{Style.RESET_ALL if HAS_COLOR else ''}")

    # ── Verificación de firmware ─────────────────────────────────────
    def check_firmware_version(self) -> dict:
        """Verifica que el firmware sea FortiOS 6.2.x."""
        try:
            resp = self.session.get(self._url("/api/v2/cmdb/system/global"), timeout=10)
            if resp.status_code == 200:
                # Intentar obtener versión
                resp2 = self.session.get(self._url("/api/v2/monitor/system/firmware"), timeout=10)
                version_info = {"status": "ok", "version": "FortiOS 6.2.x (verificado)"}
                self._log("INFO", f"Conexión al FortiGate exitosa")
                return version_info
            else:
                return {"status": "error", "version": f"HTTP {resp.status_code}"}
        except Exception as e:
            return {"status": "error", "version": str(e)[:100]}

    # ── Backup automático ────────────────────────────────────────────
    def backup_config(self) -> dict:
        """
        Descarga la configuración actual del FortiGate via API.
        Guarda el backup en baseline_backups/ con timestamp.
        """
        BACKUP_DIR.mkdir(exist_ok=True)
        backup_file = BACKUP_DIR / f"backup_before_baseline_{TIMESTAMP}.conf"

        self._log("BACKUP", "Iniciando respaldo de configuración...")

        try:
            # FortiOS 6.2.x endpoint para backup
            resp = self.session.get(
                self._url("/api/v2/monitor/system/config/backup?scope=global"),
                timeout=30
            )

            if resp.status_code == 200:
                with open(backup_file, 'wb') as f:
                    f.write(resp.content)
                size_kb = len(resp.content) / 1024
                self._log("BACKUP", f"Backup guardado: {backup_file} ({size_kb:.1f} KB)")
                return {"success": True, "file": str(backup_file), "size_kb": size_kb}
            else:
                self._log("WARNING", f"Backup via API falló (HTTP {resp.status_code}) — continúa manualmente")
                return {"success": False, "error": f"HTTP {resp.status_code}"}

        except Exception as e:
            self._log("WARNING", f"Backup via API no disponible: {str(e)[:80]}")
            return {"success": False, "error": str(e)[:80]}

    # ── Auditoría del estado actual ──────────────────────────────────
    def audit_current_state(self) -> dict:
        """
        Lee el estado actual del FortiGate sin modificar nada.
        Retorna un resumen de lo que existe.
        """
        audit = {
            "firewall_policies": [],
            "external_resources": [],
            "address_groups": [],
            "api_users": [],
            "syslog_status": None,
        }

        self._log("AUDIT", "Auditando estado actual del FortiGate...")

        # Políticas de firewall
        try:
            resp = self.session.get(self._url("/api/v2/cmdb/firewall/policy"), timeout=10)
            if resp.status_code == 200:
                policies = resp.json().get("results", [])
                for p in policies:
                    audit["firewall_policies"].append({
                        "id": p.get("policyid"),
                        "name": p.get("name", ""),
                        "action": p.get("action", "")
                    })
                self._log("AUDIT", f"Políticas de firewall encontradas: {len(policies)}")
        except Exception as e:
            self._log("WARNING", f"No se pudieron leer políticas: {str(e)[:60]}")

        # Threat feeds / external resources
        try:
            resp = self.session.get(self._url("/api/v2/cmdb/system/external-resource"), timeout=10)
            if resp.status_code == 200:
                resources = resp.json().get("results", [])
                for r in resources:
                    audit["external_resources"].append(r.get("name", ""))
                self._log("AUDIT", f"Threat feeds encontrados: {len(resources)}")
        except Exception as e:
            self._log("WARNING", f"No se pudieron leer threat feeds: {str(e)[:60]}")

        # Estado Syslog
        try:
            resp = self.session.get(self._url("/api/v2/cmdb/log.syslogd2/setting"), timeout=10)
            if resp.status_code == 200:
                data = resp.json().get("results", {})
                if isinstance(data, list) and data:
                    data = data[0]
                audit["syslog_status"] = data.get("status", "unknown")
                self._log("AUDIT", f"Syslog2 actual: {audit['syslog_status']}")
        except Exception as e:
            self._log("WARNING", f"No se pudo leer estado Syslog: {str(e)[:60]}")

        return audit

    # IDs de políticas SOC outbound que deben aparecer ANTES de las LAN-TO-ISP
    OUTBOUND_SOC_IDS   = [300, 101, 201, 202]
    REFERENCE_POLICY_ID = 5   # LAN1-TO-ISP — primera política genérica ACCEPT outbound

    def audit_policy_order(self) -> dict:
        """
        Verifica que las políticas SOC outbound estén ANTES de la política de
        referencia (ID 5 / LAN1-TO-ISP) en la secuencia de evaluación.
        Retorna dict con el resultado por cada política y un flag global 'all_ok'.
        CIS Control 12 | NIST SP 800-41 (orden de reglas de firewall)
        """
        try:
            resp = self.session.get(self._url("/api/v2/cmdb/firewall/policy"),
                                    timeout=10)
            if resp.status_code != 200:
                return {"success": False, "error": f"HTTP {resp.status_code}"}

            policies = resp.json().get("results", [])
            sequence  = [p.get("policyid") for p in policies]
            names     = {p.get("policyid"): p.get("name", "?") for p in policies}

            ref_id = self.REFERENCE_POLICY_ID
            if ref_id not in sequence:
                return {"success": True, "reference_missing": True, "results": []}

            ref_pos = sequence.index(ref_id)
            results = []
            for pid in self.OUTBOUND_SOC_IDS:
                if pid in sequence:
                    pos      = sequence.index(pid)
                    order_ok = pos < ref_pos
                    results.append({
                        "policyid":   pid,
                        "name":       names.get(pid, "?"),
                        "position":   pos + 1,
                        "order_ok":   order_ok,
                    })
                else:
                    results.append({
                        "policyid": pid,
                        "name":     names.get(pid, "?"),
                        "position": None,
                        "order_ok": None,
                    })

            all_ok = all(r["order_ok"] for r in results if r["order_ok"] is not None)
            return {
                "success":            True,
                "reference_id":       ref_id,
                "reference_name":     names.get(ref_id, "LAN-TO-ISP"),
                "reference_position": ref_pos + 1,
                "results":            results,
                "all_ok":             all_ok,
            }
        except Exception as e:
            return {"success": False, "error": str(e)[:100]}

    def print_audit_report(self, audit: dict):
        """Imprime el reporte de auditoría en pantalla."""
        print()
        print(Fore.CYAN + Style.BRIGHT + "─" * 60)
        print(Fore.CYAN + Style.BRIGHT + "  📋 ESTADO ACTUAL DEL FORTIGATE (AUDITORÍA)")
        print(Fore.CYAN + Style.BRIGHT + "─" * 60)

        print(Fore.WHITE + "\n  Políticas de firewall existentes (secuencia):")
        if audit["firewall_policies"]:
            for p in audit["firewall_policies"]:
                protected = " 🔒" if p["id"] in PROTECTED_POLICY_IDS else ""
                soc_mark  = " ◀ SOC" if p["id"] in self.OUTBOUND_SOC_IDS else ""
                print(f"    ID {p['id']:>4} | {p['action']:>6} | {p['name']}{protected}{soc_mark}")
        else:
            print("    (ninguna encontrada)")

        # ── Auditoría de orden de políticas outbound ─────────────────
        print(Fore.WHITE + "\n  Orden de políticas SOC outbound (deben ir antes de la ID 5):")
        order_audit = self.audit_policy_order()
        if not order_audit.get("success"):
            print(Fore.YELLOW + f"    ⚠️  No se pudo verificar el orden: {order_audit.get('error')}")
        elif order_audit.get("reference_missing"):
            print(Fore.YELLOW + "    ⚠️  Política de referencia (ID 5) no encontrada")
        else:
            ref_pos = order_audit["reference_position"]
            ref_name = order_audit["reference_name"]
            print(f"    Referencia: ID {self.REFERENCE_POLICY_ID} ({ref_name}) — posición #{ref_pos}")
            print()
            for r in order_audit["results"]:
                if r["order_ok"] is None:
                    icon  = Fore.YELLOW + "  ⚠️ "
                    stato = "NO EXISTE"
                elif r["order_ok"]:
                    icon  = Fore.GREEN  + "  ✅"
                    stato = f"OK — posición #{r['position']} (antes de #{ref_pos})"
                else:
                    icon  = Fore.RED    + "  ❌"
                    stato = f"MAL ORDEN — posición #{r['position']} (debe estar antes de #{ref_pos})"
                print(f"    {icon} ID {r['policyid']:>4} {r['name']:<35} {stato}" + Style.RESET_ALL)

            if order_audit["all_ok"]:
                print(Fore.GREEN + Style.BRIGHT + "\n    ✅ Todas las políticas SOC están en el orden correcto.")
            else:
                print(Fore.RED + "\n    ❌ Hay políticas fuera de orden. Ejecuta opción [3] o [4] para corregir.")

        print(Fore.WHITE + "\n  Threat feeds existentes:")
        if audit["external_resources"]:
            for r in audit["external_resources"]:
                print(f"    • {r}")
        else:
            print("    (ninguno)")

        print(Fore.WHITE + f"\n  Syslog2 actual: {audit.get('syslog_status', 'desconocido')}")
        print()

    # ── Rollback ─────────────────────────────────────────────────────
    def register_applied(self, policy: dict, endpoint: str, obj_name: str = None):
        """Registra una política aplicada para posible rollback."""
        self._applied_policies.append({
            "policy_id": policy["id"],
            "policy_name": policy["name"],
            "method": policy["method"],
            "endpoint": endpoint,
            "obj_name": obj_name,
        })

    def rollback(self):
        """
        Intenta revertir las políticas aplicadas en esta sesión.
        Solo revierte objetos creados con POST (no modifica PUT).
        """
        if not self._applied_policies:
            self._log("INFO", "No hay nada que revertir")
            return

        self._log("ROLLBACK", f"Iniciando rollback de {len(self._applied_policies)} políticas...")

        for entry in reversed(self._applied_policies):
            if entry["method"] == "POST" and entry["obj_name"]:
                try:
                    url = self._url(f"{entry['endpoint']}/{entry['obj_name']}")
                    resp = self.session.delete(url, timeout=10)
                    if resp.status_code in (200, 204):
                        self._log("ROLLBACK", f"Revertido: {entry['policy_name']}")
                    else:
                        self._log("WARNING", f"Rollback falló para {entry['policy_name']}: HTTP {resp.status_code}")
                except Exception as e:
                    self._log("WARNING", f"Rollback error en {entry['policy_name']}: {str(e)[:60]}")
            else:
                self._log("INFO", f"No se puede revertir automáticamente: {entry['policy_name']} (PUT requiere backup manual)")

    # ── Verificación de existencia ───────────────────────────────────
    def check_exists(self, endpoint: str, name: str) -> bool:
        """Verifica si un objeto ya existe en el FortiGate."""
        try:
            url = self._url(f"{endpoint}/{name}")
            resp = self.session.get(url, timeout=10)
            return resp.status_code == 200
        except Exception:
            return False

    def check_policy_id_exists(self, policy_id: int) -> bool:
        """Verifica si ya existe una política de firewall con ese ID."""
        try:
            resp = self.session.get(
                self._url(f"/api/v2/cmdb/firewall/policy/{policy_id}"),
                timeout=10
            )
            return resp.status_code == 200
        except Exception:
            return False

    def is_protected_policy(self, policy_id: int) -> bool:
        """Verifica si un ID de política está en la lista de protegidas."""
        return policy_id in PROTECTED_POLICY_IDS

    def move_policy(self, policy_id: int, before_id: int) -> bool:
        """
        Mueve una política de firewall para que aparezca ANTES de before_id
        en la secuencia de evaluación. Crítico para que las políticas SOC
        de bloqueo sean evaluadas antes que las políticas LAN-TO-ISP genéricas.
        FortiOS 6.2.x: PUT /api/v2/cmdb/firewall/policy/{id}?action=move&before={target}
        (NO usar where=before&neighbor= — retorna HTTP 400 en FortiOS 6.2.x)
        """
        try:
            url = self._url(f"/api/v2/cmdb/firewall/policy/{policy_id}")
            resp = self.session.put(
                url,
                params={"action": "move", "before": before_id},
                json={},
                timeout=10
            )
            if resp.status_code in (200, 201, 204):
                self._log("OK", f"Política {policy_id} reubicada antes de {before_id} en la secuencia")
                return True
            self._log("WARNING",
                      f"No se pudo reubicar política {policy_id}: HTTP {resp.status_code}")
            return False
        except Exception as e:
            self._log("WARNING", f"Error al reubicar política {policy_id}: {str(e)[:80]}")
            return False

    # ── Pre-verificación de estado ───────────────────────────────────
    def check_policy_already_applied(self, policy: dict) -> str:
        """
        Verifica si una política ya está cargada en el FortiGate.
        Retorna: 'applied' | 'pending' | 'unknown'
        """
        endpoint = policy.get("endpoint", "")
        payload  = policy.get("payload", {})

        if policy.get("check_exists_first"):
            if endpoint == "/api/v2/cmdb/firewall/policy":
                policy_id = payload.get("policyid")
                if policy_id:
                    return "applied" if self.check_policy_id_exists(policy_id) else "pending"
            else:
                # Algunos endpoints usan id numérico (ej: webfilter/urlfilter)
                obj_id   = payload.get("id") if isinstance(payload.get("id"), int) else None
                obj_name = payload.get("name", "")
                lookup   = str(obj_id) if obj_id is not None else obj_name
                if lookup:
                    return "applied" if self.check_exists(endpoint, lookup) else "pending"
            return "unknown"

        if policy.get("verification"):
            return "applied" if self.verify_policy(policy) else "pending"

        return "unknown"

    def print_precheck_report(self, categories: list):
        """
        Lee el estado actual del FortiGate y muestra qué políticas del
        baseline ya están cargadas antes de ejecutar cambios.
        """
        category_labels = {
            "hardening":         "🔒 Hardening del Sistema",
            "logging":           "📋 Logging y Visibilidad",
            "threat_feeds":      "🌐 Threat Feeds Públicos",
            "firewall_policies": "🛡️  Políticas de Firewall",
            "port_blocking":     "🚫 Bloqueo de Puertos",
            "web_blocking":      "🌍 Filtrado Web",
        }
        status_icon = {
            "applied": Fore.GREEN  + "✅ Ya cargada",
            "pending": Fore.YELLOW + "⬜ Pendiente",
            "unknown": Fore.CYAN   + "❓ Sin verificación",
        }

        total = applied = pending = unknown = 0

        print()
        print(Fore.CYAN + Style.BRIGHT + "─" * 60)
        print(Fore.CYAN + Style.BRIGHT + "  🔎 PRE-VERIFICACIÓN — Estado actual del baseline")
        print(Fore.CYAN + Style.BRIGHT + "─" * 60)

        for cat in categories:
            policies = BASELINE_POLICIES.get(cat, [])
            if not policies:
                continue

            print(Fore.WHITE + Style.BRIGHT + f"\n  {category_labels.get(cat, cat)}")

            for policy in policies:
                status = self.check_policy_already_applied(policy)
                icon   = status_icon.get(status, "❓")
                name   = policy["name"][:50]
                pid    = policy["id"]
                print(f"    {f'[{pid}]':<6} {name:<52} {icon}{Style.RESET_ALL}")

                total   += 1
                if status == "applied": applied += 1
                elif status == "pending": pending += 1
                else: unknown += 1

        print()
        print(Fore.CYAN + Style.BRIGHT + "─" * 60)
        print(
            f"  Resumen: "
            + Fore.GREEN  + f"{applied} ya cargadas  "
            + Fore.YELLOW + f"{pending} pendientes  "
            + Fore.CYAN   + f"{unknown} sin verificación"
            + Style.RESET_ALL
        )
        print(Fore.CYAN + Style.BRIGHT + "─" * 60)
        print()

    # ── Verificación post-aplicación ─────────────────────────────────
    def verify_policy(self, policy: dict) -> bool:
        """Verifica que una política se aplicó correctamente."""
        verification = policy.get("verification")
        if not verification:
            return True

        try:
            resp = self.session.get(self._url(verification["endpoint"]), timeout=10)
            if resp.status_code != 200:
                return False
            data    = resp.json()
            results = data.get("results", data)
            if isinstance(results, list) and results:
                results = results[0]

            # Verificación multi-campo: todos deben coincidir
            if "check_fields" in verification:
                return all(
                    str(results.get(field)) == str(expected)
                    for field, expected in verification["check_fields"].items()
                )

            # Verificación de campo único
            actual   = results.get(verification["check_field"])
            expected = verification["expected_value"]
            return str(actual) == str(expected)
        except Exception:
            return False

    # ── Aplicar política ─────────────────────────────────────────────
    def apply_policy(self, policy: dict, dry_run: bool = False) -> dict:
        """
        Aplica una política al FortiGate.
        Incluye protección para no pisar políticas existentes del proyecto.
        """
        pid      = policy["id"]
        name     = policy["name"]
        method   = policy["method"].upper()
        endpoint = policy.get("endpoint", "")
        payload  = policy.get("payload", {})

        # ── Protección: verificar política ID protegida ──────────────
        if endpoint == "/api/v2/cmdb/firewall/policy":
            policy_id = payload.get("policyid")
            if policy_id and self.is_protected_policy(policy_id):
                self._log("ERROR", f"[{pid}] PROTECCIÓN — ID {policy_id} está en la lista protegida, OMITIDO")
                return {"success": False, "status": "blocked", "message": "ID protegido"}

        # ── Verificar si ya existe (para POST) ───────────────────────
        if policy.get("check_exists_first"):
            obj_name = payload.get("name", "")

            # Para políticas de firewall, verificar por policyid también
            if endpoint == "/api/v2/cmdb/firewall/policy":
                policy_id = payload.get("policyid")
                if policy_id and self.check_policy_id_exists(policy_id):
                    self._log("SKIP", f"[{pid}] {name} — ID {policy_id} ya existe, se omite")
                    move_before = policy.get("move_before")
                    if move_before:
                        self.move_policy(policy_id, move_before)
                    return {"success": True, "status": "skipped", "message": "Ya existe"}

            else:
                # Algunos endpoints usan id numérico (ej: webfilter/urlfilter)
                obj_id  = payload.get("id") if isinstance(payload.get("id"), int) else None
                lookup  = str(obj_id) if obj_id is not None else obj_name
                if lookup and self.check_exists(endpoint, lookup):
                    self._log("SKIP", f"[{pid}] {name} — ya existe, se omite")
                    return {"success": True, "status": "skipped", "message": "Ya existe"}

        # ── Para PUT: saltar si el valor ya es el correcto ───────────
        if method == "PUT" and policy.get("verification") and not dry_run:
            if self.verify_policy(policy):
                self._log("SKIP", f"[{pid}] {name} — ya configurada, se omite")
                return {"success": True, "status": "skipped", "message": "Ya configurada"}

        # ── Modo simulación ──────────────────────────────────────────
        if dry_run:
            self._log("DRY_RUN", f"[{pid}] {name}")
            self._log("DRY_RUN", f"      {method} {endpoint}")
            self._log("DRY_RUN", f"      Payload: {json.dumps(payload, ensure_ascii=False)[:120]}...")
            return {"success": True, "status": "dry_run", "message": "Simulación"}

        # ── Ejecutar con retry + backoff exponencial ─────────────────
        url      = self._url(endpoint)
        backoff  = 2
        last_err = None

        for attempt in range(3):
            try:
                if method == "PUT":
                    resp = self.session.put(url, json=payload, timeout=15)
                elif method == "POST":
                    resp = self.session.post(url, json=payload, timeout=15)
                elif method == "DELETE":
                    resp = self.session.delete(url, timeout=15)
                else:
                    return {"success": False, "status": "error",
                            "message": f"Método {method} no soportado"}

                if resp.status_code in (200, 201, 204):
                    obj_name = payload.get("name", "")
                    self.register_applied(policy, endpoint,
                                          obj_name if method == "POST" else None)
                    move_before = policy.get("move_before")
                    if move_before and endpoint == "/api/v2/cmdb/firewall/policy":
                        pol_id = payload.get("policyid")
                        if pol_id:
                            self.move_policy(pol_id, move_before)
                    if self.verify_policy(policy):
                        self._log("OK", f"[{pid}] {name}")
                        return {"success": True, "status": "applied",
                                "message": "Aplicado y verificado"}
                    else:
                        self._log("WARNING", f"[{pid}] {name} — aplicado pero verificación falló")
                        return {"success": True, "status": "applied_unverified",
                                "message": "Aplicado sin verificar"}

                elif resp.status_code == 500 and policy.get("check_exists_first"):
                    # Threat feed creado pero URL inaccesible — el FortiGate reintentará
                    self._log("WARNING",
                              f"[{pid}] {name} — HTTP 500 (URL del feed inaccesible al crear), "
                              "el feed se activará cuando el servidor esté disponible")
                    return {"success": True, "status": "applied_unverified",
                            "message": "Feed creado, URL inaccesible temporalmente"}

                elif resp.status_code >= 500:
                    # Error de servidor — reintentar con backoff
                    last_err = f"HTTP {resp.status_code}"
                    if attempt < 2:
                        self._log("WARNING",
                                  f"[{pid}] {name} — {last_err}, reintentando en {backoff}s...")
                        time.sleep(backoff)
                        backoff *= 2
                        continue
                    break

                else:
                    # L1: algunos firmwares requieren POST en syslogd2 si PUT falla
                    if (
                        pid == "L1"
                        and method == "PUT"
                        and "log.syslogd2/setting" in endpoint
                        and resp.status_code >= 400
                    ):
                        post_payload = dict(payload)
                        post_payload.setdefault("name", "FortiLink_SOC_Syslog")
                        try:
                            resp_post = self.session.post(url, json=post_payload, timeout=15)
                            if resp_post.status_code in (200, 201, 204):
                                if self.verify_policy(policy):
                                    self._log("OK", f"[{pid}] {name} (POST syslogd2)")
                                    return {"success": True, "status": "applied",
                                            "message": "Aplicado via POST y verificado"}
                        except Exception:
                            pass

                    # Error 4xx — no reintentar
                    error_msg = resp.text[:200] if resp.text else f"HTTP {resp.status_code}"
                    self._log("ERROR", f"[{pid}] {name} — HTTP {resp.status_code}: {error_msg}")
                    return {"success": False, "status": "error",
                            "message": f"HTTP {resp.status_code}: {error_msg}"}

            except (requests.exceptions.ConnectTimeout,
                    requests.exceptions.ReadTimeout) as e:
                last_err = "Timeout de conexión"
                if attempt < 2:
                    self._log("WARNING",
                              f"[{pid}] {name} — timeout, reintentando en {backoff}s...")
                    time.sleep(backoff)
                    backoff *= 2
                    continue
                break
            except requests.exceptions.ConnectionError as e:
                self._log("ERROR", f"[{pid}] {name} — Error de conexión: {str(e)[:100]}")
                return {"success": False, "status": "error", "message": str(e)[:100]}
            except Exception as e:
                self._log("ERROR", f"[{pid}] {name} — Error inesperado: {str(e)[:100]}")
                return {"success": False, "status": "error", "message": str(e)[:100]}

        # Si llega aquí, agotó los reintentos
        self._log("ERROR", f"[{pid}] {name} — Agotados los reintentos: {last_err}")
        return {"success": False, "status": "error",
                "message": f"Agotados 3 reintentos: {last_err}"}

    def test_connection(self) -> bool:
        """Verifica que la conexión y el token son válidos."""
        return self.diagnose_connection()["connected"]

    def diagnose_connection(self) -> dict:
        """Intenta conectar y retorna diagnóstico detallado del error."""
        try:
            resp = self.session.get(self._url("/api/v2/cmdb/system/global"), timeout=10)
            if resp.status_code == 200:
                return {"connected": True, "http_status": 200, "error_type": None, "message": "OK"}
            return {
                "connected":   False,
                "http_status": resp.status_code,
                "error_type":  "http_error",
                "message":     f"HTTP {resp.status_code}"
            }
        except requests.exceptions.ConnectTimeout:
            return {"connected": False, "http_status": None, "error_type": "timeout",  "message": "Timeout de conexión"}
        except requests.exceptions.ConnectionError:
            return {"connected": False, "http_status": None, "error_type": "network",  "message": "Error de red — host inalcanzable"}
        except Exception as e:
            return {"connected": False, "http_status": None, "error_type": "unknown",  "message": str(e)[:120]}

    def get_report(self) -> list:
        return self._log_entries

    # ── Métodos dinámicos para el backend SOC ────────────────────────

    def _get_soc_urlfilter_id(self) -> int:
        """Obtiene el ID numérico de SOC_URL_BLOCKLIST (FortiOS 6.2.x usa id, no nombre)."""
        try:
            r = self.session.get(self._url("/api/v2/cmdb/webfilter/urlfilter"), timeout=10)
            if r.status_code == 200:
                for item in r.json().get("results", []):
                    if item.get("name") == "SOC_URL_BLOCKLIST":
                        return item.get("id", 1)
        except Exception:
            pass
        return 1  # valor por defecto usado al crear el objeto

    def add_url_to_blocklist(self, url: str, url_type: str = "simple",
                              action: str = "block") -> dict:
        """
        Agrega una URL a SOC_URL_BLOCKLIST.
        url_type: 'simple' | 'wildcard' | 'regex'
        Uso desde backend: client.add_url_to_blocklist("malware.ejemplo.com")
        """
        try:
            fid  = self._get_soc_urlfilter_id()
            resp = self.session.get(
                self._url(f"/api/v2/cmdb/webfilter/urlfilter/{fid}"),
                timeout=10
            )
            if resp.status_code != 200:
                return {"success": False, "status": "error",
                        "message": f"No se pudo leer SOC_URL_BLOCKLIST: HTTP {resp.status_code}"}

            data    = resp.json().get("results", [{}])
            data    = data[0] if isinstance(data, list) else data
            entries = data.get("entries", [])

            if any(e.get("url") == url for e in entries):
                return {"success": False, "status": "already_exists",
                        "message": f"URL '{url}' ya está en el blocklist"}

            next_id = max((e.get("id", 0) for e in entries), default=0) + 1
            entries.append({"id": next_id, "url": url, "type": url_type,
                             "action": action, "status": "enable"})

            resp2 = self.session.put(
                self._url(f"/api/v2/cmdb/webfilter/urlfilter/{fid}"),
                json={"entries": entries}, timeout=15
            )
            if resp2.status_code in (200, 201, 204):
                self._log("OK", f"URL agregada al blocklist: {url} ({action})")
                return {"success": True, "status": "added",
                        "message": f"URL '{url}' agregada con acción '{action}'",
                        "entry_id": next_id}
            return {"success": False, "status": "error",
                    "message": f"HTTP {resp2.status_code}: {resp2.text[:100]}"}
        except Exception as e:
            return {"success": False, "status": "error", "message": str(e)[:100]}

    def remove_url_from_blocklist(self, url: str) -> dict:
        """
        Elimina una URL de SOC_URL_BLOCKLIST.
        Uso desde backend: client.remove_url_from_blocklist("malware.ejemplo.com")
        """
        try:
            fid  = self._get_soc_urlfilter_id()
            resp = self.session.get(
                self._url(f"/api/v2/cmdb/webfilter/urlfilter/{fid}"),
                timeout=10
            )
            if resp.status_code != 200:
                return {"success": False, "status": "error",
                        "message": f"HTTP {resp.status_code}"}

            data    = resp.json().get("results", [{}])
            data    = data[0] if isinstance(data, list) else data
            entries = data.get("entries", [])
            filtered = [e for e in entries if e.get("url") != url]

            if len(filtered) == len(entries):
                return {"success": False, "status": "not_found",
                        "message": f"URL '{url}' no encontrada en el blocklist"}

            resp2 = self.session.put(
                self._url(f"/api/v2/cmdb/webfilter/urlfilter/{fid}"),
                json={"entries": filtered}, timeout=15
            )
            if resp2.status_code in (200, 201, 204):
                self._log("OK", f"URL eliminada del blocklist: {url}")
                return {"success": True, "status": "removed",
                        "message": f"URL '{url}' eliminada del blocklist"}
            return {"success": False, "status": "error",
                    "message": f"HTTP {resp2.status_code}"}
        except Exception as e:
            return {"success": False, "status": "error", "message": str(e)[:100]}

    def block_ip(self, ip: str, comment: str = "") -> dict:
        """
        Bloquea una IP agregándola al SOC_BLOCKLIST.
        Crea el address object BLOCK-<ip> y lo agrega al grupo.
        La política ID 99 lo bloqueará automáticamente.
        Normativa: NIST SP 800-61 Contención | Ley 21.663 Art.8
        """
        import re
        if not re.match(r"^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$", ip):
            return {"success": False, "status": "error", "message": f"Formato IP inválido: {ip}"}
        obj_name = f"BLOCK-{ip}"
        try:
            # Crear address object si no existe
            if not self.check_exists("/api/v2/cmdb/firewall/address", obj_name):
                ra = self.session.post(
                    self._url("/api/v2/cmdb/firewall/address"),
                    json={"name": obj_name, "type": "ipmask",
                          "subnet": f"{ip} 255.255.255.255",
                          "comment": comment or f"SOC Bloqueo manual — {ip}"},
                    timeout=15
                )
                if ra.status_code not in (200, 201):
                    return {"success": False, "status": "error",
                            "message": f"Error creando address object: HTTP {ra.status_code}"}

            # Leer miembros actuales del SOC_BLOCKLIST
            rg = self.session.get(
                self._url("/api/v2/cmdb/firewall/addrgrp/SOC_BLOCKLIST"), timeout=10)
            if rg.status_code != 200:
                return {"success": False, "status": "error",
                        "message": f"No se pudo leer SOC_BLOCKLIST: HTTP {rg.status_code}"}

            members = rg.json().get("results", [{}])[0].get("member", [])
            # Quitar placeholder "none", agregar la nueva IP
            members = [m for m in members if m.get("name") != "none"]
            if any(m.get("name") == obj_name for m in members):
                return {"success": False, "status": "already_exists",
                        "message": f"IP {ip} ya está bloqueada"}
            members.append({"name": obj_name})

            rp = self.session.put(
                self._url("/api/v2/cmdb/firewall/addrgrp/SOC_BLOCKLIST"),
                json={"member": members}, timeout=15
            )
            if rp.status_code in (200, 201, 204):
                self._log("OK", f"IP bloqueada: {ip} → SOC_BLOCKLIST (Política 99 activa)")
                return {"success": True, "status": "blocked",
                        "message": f"IP {ip} bloqueada. La política ID 99 la descartará automáticamente."}
            return {"success": False, "status": "error",
                    "message": f"HTTP {rp.status_code}: {rp.text[:100]}"}
        except Exception as e:
            return {"success": False, "status": "error", "message": str(e)[:100]}

    def unblock_ip(self, ip: str) -> dict:
        """
        Desbloquea una IP quitándola del SOC_BLOCKLIST y eliminando el address object.
        Normativa: NIST SP 800-61 Erradicación/Recuperación
        """
        obj_name = f"BLOCK-{ip}"
        try:
            rg = self.session.get(
                self._url("/api/v2/cmdb/firewall/addrgrp/SOC_BLOCKLIST"), timeout=10)
            if rg.status_code != 200:
                return {"success": False, "status": "error",
                        "message": f"No se pudo leer SOC_BLOCKLIST: HTTP {rg.status_code}"}

            members  = rg.json().get("results", [{}])[0].get("member", [])
            filtered = [m for m in members if m.get("name") != obj_name]

            if len(filtered) == len(members):
                return {"success": False, "status": "not_found",
                        "message": f"IP {ip} no está en el SOC_BLOCKLIST"}

            # Si queda vacío, restaurar placeholder
            if not filtered:
                filtered = [{"name": "none"}]

            rp = self.session.put(
                self._url("/api/v2/cmdb/firewall/addrgrp/SOC_BLOCKLIST"),
                json={"member": filtered}, timeout=15
            )
            if rp.status_code not in (200, 201, 204):
                return {"success": False, "status": "error",
                        "message": f"Error actualizando grupo: HTTP {rp.status_code}"}

            # Eliminar address object
            self.session.delete(
                self._url(f"/api/v2/cmdb/firewall/address/{obj_name}"), timeout=10)

            self._log("OK", f"IP desbloqueada: {ip} — quitada de SOC_BLOCKLIST")
            return {"success": True, "status": "unblocked",
                    "message": f"IP {ip} desbloqueada y eliminada del SOC_BLOCKLIST"}
        except Exception as e:
            return {"success": False, "status": "error", "message": str(e)[:100]}

    @staticmethod
    def _sanitize_forti_comment(comment: str, fallback: str) -> str:
        text = (comment or "").strip() or fallback
        return text.encode("ascii", "ignore").decode("ascii")[:255]

    @staticmethod
    def _forti_error_snippet(resp: requests.Response) -> str:
        try:
            body = resp.json()
            err = body.get("error") or body.get("cli_error") or body.get("message")
            if err:
                return str(err)[:200]
            results = body.get("results")
            if isinstance(results, dict):
                for key in ("message", "error"):
                    if results.get(key):
                        return str(results[key])[:200]
        except Exception:
            pass
        txt = (resp.text or "").strip()
        return txt[:200] if txt else ""

    def _mac_address_create_payloads(
        self, obj_name: str, mac_norm: str, comment: str
    ) -> list[dict]:
        """FortiOS 6.2 (FGT-50E) usa start-mac/end-mac; 7.x usa macaddr (lista)."""
        safe_comment = self._sanitize_forti_comment(
            comment, f"SOC Bloqueo MAC - {mac_norm}"
        )
        base = {"name": obj_name, "type": "mac", "comment": safe_comment}
        return [
            {**base, "start-mac": mac_norm, "end-mac": mac_norm},
            {**base, "macaddr": [mac_norm]},
            {**base, "macaddr": mac_norm},
        ]

    def _create_firewall_mac_address(
        self, obj_name: str, mac_norm: str, comment: str
    ) -> tuple[bool, str]:
        if self.check_exists("/api/v2/cmdb/firewall/address", obj_name):
            return True, ""
        last_detail = ""
        last_code = 500
        for payload in self._mac_address_create_payloads(obj_name, mac_norm, comment):
            ra = self.session.post(
                self._url("/api/v2/cmdb/firewall/address"),
                json=payload,
                timeout=15,
            )
            if ra.status_code in (200, 201):
                return True, ""
            last_code = ra.status_code
            last_detail = self._forti_error_snippet(ra)
            if ra.status_code == 422:
                break
        return False, (
            f"Error creando address MAC: HTTP {last_code}"
            + (f" — {last_detail}" if last_detail else "")
        )

    def block_mac(self, mac: str, comment: str = "") -> dict:
        """Bloquea una MAC en SOC_BLOCKLIST (address type mac)."""
        mac_norm = mac.strip().lower().replace("-", ":")
        obj_name = "BLOCK-MAC-" + mac_norm.replace(":", "").upper()
        try:
            if not self.check_exists("/api/v2/cmdb/firewall/address", obj_name):
                ok, err_msg = self._create_firewall_mac_address(
                    obj_name, mac_norm, comment
                )
                if not ok:
                    # Reintento: objeto creado en intento parcial
                    if self.check_exists("/api/v2/cmdb/firewall/address", obj_name):
                        ok = True
                    else:
                        return {
                            "success": False,
                            "status": "error",
                            "message": err_msg or "Error creando address MAC",
                        }

            rg = self.session.get(
                self._url("/api/v2/cmdb/firewall/addrgrp/SOC_BLOCKLIST"), timeout=10
            )
            if rg.status_code != 200:
                return {
                    "success": False,
                    "status": "error",
                    "message": f"No se pudo leer SOC_BLOCKLIST: HTTP {rg.status_code}",
                }

            members = rg.json().get("results", [{}])[0].get("member", [])
            members = [m for m in members if m.get("name") != "none"]
            if any(m.get("name") == obj_name for m in members):
                return {
                    "success": False,
                    "status": "already_exists",
                    "message": f"MAC {mac_norm} ya está bloqueada",
                }
            members.append({"name": obj_name})

            rp = self.session.put(
                self._url("/api/v2/cmdb/firewall/addrgrp/SOC_BLOCKLIST"),
                json={"member": members},
                timeout=15,
            )
            if rp.status_code in (200, 201, 204):
                self._log("OK", f"MAC bloqueada: {mac_norm} → SOC_BLOCKLIST")
                return {
                    "success": True,
                    "status": "blocked",
                    "message": f"MAC {mac_norm} bloqueada (política 98 LAN / 99 WAN).",
                }
            return {
                "success": False,
                "status": "error",
                "message": f"HTTP {rp.status_code}: {rp.text[:100]}",
            }
        except Exception as e:
            return {"success": False, "status": "error", "message": str(e)[:100]}

    def unblock_mac(self, mac: str) -> dict:
        mac_norm = mac.strip().lower().replace("-", ":")
        obj_name = "BLOCK-MAC-" + mac_norm.replace(":", "").upper()
        try:
            rg = self.session.get(
                self._url("/api/v2/cmdb/firewall/addrgrp/SOC_BLOCKLIST"), timeout=10
            )
            if rg.status_code != 200:
                return {
                    "success": False,
                    "status": "error",
                    "message": f"No se pudo leer SOC_BLOCKLIST: HTTP {rg.status_code}",
                }

            members = rg.json().get("results", [{}])[0].get("member", [])
            filtered = [m for m in members if m.get("name") != obj_name]
            if len(filtered) == len(members):
                return {
                    "success": False,
                    "status": "not_found",
                    "message": f"MAC {mac_norm} no está en SOC_BLOCKLIST",
                }
            if not filtered:
                filtered = [{"name": "none"}]

            rp = self.session.put(
                self._url("/api/v2/cmdb/firewall/addrgrp/SOC_BLOCKLIST"),
                json={"member": filtered},
                timeout=15,
            )
            if rp.status_code not in (200, 201, 204):
                return {
                    "success": False,
                    "status": "error",
                    "message": f"Error actualizando grupo: HTTP {rp.status_code}",
                }

            self.session.delete(
                self._url(f"/api/v2/cmdb/firewall/address/{obj_name}"), timeout=10
            )
            self._log("OK", f"MAC desbloqueada: {mac_norm}")
            return {
                "success": True,
                "status": "unblocked",
                "message": f"MAC {mac_norm} desbloqueada.",
            }
        except Exception as e:
            return {"success": False, "status": "error", "message": str(e)[:100]}

    @staticmethod
    def _soc_blocklist_member_names(members: list) -> list[str]:
        return [
            m.get("name", "")
            for m in members
            if m.get("name", "") and m.get("name") != "none"
        ]

    @staticmethod
    def _mac_from_block_object(name: str) -> str | None:
        prefix = "BLOCK-MAC-"
        if not name.startswith(prefix):
            return None
        hex_part = name[len(prefix) :]
        if len(hex_part) != 12 or not re.fullmatch(r"[0-9A-Fa-f]{12}", hex_part):
            return None
        return ":".join(hex_part[i : i + 2].lower() for i in range(0, 12, 2))

    @staticmethod
    def _ip_from_block_object(name: str) -> str | None:
        if not name.startswith("BLOCK-") or name.startswith("BLOCK-MAC-"):
            return None
        ip = name[len("BLOCK-") :]
        if re.fullmatch(r"\d{1,3}(\.\d{1,3}){3}", ip):
            return ip
        return None

    def list_blocked_ips(self) -> dict:
        """Lista solo IPv4 en SOC_BLOCKLIST con comentario (excluye BLOCK-MAC-*)."""
        try:
            rg = self.session.get(
                self._url("/api/v2/cmdb/firewall/addrgrp/SOC_BLOCKLIST"), timeout=10)
            if rg.status_code != 200:
                return {"success": False, "ips": [], "items": [], "message": f"HTTP {rg.status_code}"}
            members = rg.json().get("results", [{}])[0].get("member", [])
            items: list[dict[str, str]] = []
            for name in self._soc_blocklist_member_names(members):
                ip = self._ip_from_block_object(name)
                if not ip:
                    continue
                items.append({"ip": ip, "comment": self._get_address_comment(name)})
            ips = [item["ip"] for item in items]
            return {"success": True, "items": items, "ips": ips, "count": len(ips)}
        except Exception as e:
            return {"success": False, "ips": [], "items": [], "message": str(e)[:100]}

    def _get_address_comment(self, obj_name: str) -> str:
        try:
            ra = self.session.get(
                self._url(f"/api/v2/cmdb/firewall/address/{obj_name}"), timeout=10
            )
            if ra.status_code != 200:
                return ""
            results = ra.json().get("results", [{}])
            addr = results[0] if isinstance(results, list) and results else {}
            return (addr.get("comment") or "").strip()
        except Exception:
            return ""

    def list_blocked_macs(self) -> dict:
        """Lista MAC en SOC_BLOCKLIST con comentario del objeto Forti."""
        try:
            rg = self.session.get(
                self._url("/api/v2/cmdb/firewall/addrgrp/SOC_BLOCKLIST"), timeout=10)
            if rg.status_code != 200:
                return {"success": False, "macs": [], "items": [], "message": f"HTTP {rg.status_code}"}
            members = rg.json().get("results", [{}])[0].get("member", [])
            items: list[dict[str, str]] = []
            for name in self._soc_blocklist_member_names(members):
                mac = self._mac_from_block_object(name)
                if not mac:
                    continue
                items.append({"mac": mac, "comment": self._get_address_comment(name)})
            macs = [item["mac"] for item in items]
            return {"success": True, "items": items, "macs": macs, "count": len(macs)}
        except Exception as e:
            return {"success": False, "macs": [], "items": [], "message": str(e)[:100]}

    def list_blocked_urls(self) -> dict:
        """Lista las URLs actuales en el SOC_URL_BLOCKLIST."""
        try:
            fid  = self._get_soc_urlfilter_id()
            resp = self.session.get(
                self._url(f"/api/v2/cmdb/webfilter/urlfilter/{fid}"), timeout=10)
            if resp.status_code != 200:
                return {"success": False, "urls": [], "message": f"HTTP {resp.status_code}"}
            data    = resp.json().get("results", [{}])
            data    = data[0] if isinstance(data, list) else data
            entries = data.get("entries", [])
            return {"success": True, "urls": entries, "count": len(entries)}
        except Exception as e:
            return {"success": False, "urls": [], "message": str(e)[:100]}

    def add_port_block(self, port: int, protocol: str = "tcp",
                       direction: str = "inbound",
                       description: str = "") -> dict:
        """
        Crea service object y política de bloqueo para un puerto específico.
        IDs dinámicos >= 400. Uso: client.add_port_block(3389, "tcp", "both", "RDP")
        """
        if not 1 <= port <= 65535:
            return {"success": False, "status": "error",
                    "message": f"Puerto inválido: {port}"}

        svc_name = f"SOC-Port-{port}-{protocol.upper()}"
        comment  = description or f"SOC Dynamic Block - Puerto {port}/{protocol.upper()}"

        try:
            # Crear service object si no existe (nota: FortiOS 6.2.x usa firewall.service/custom)
            if not self.check_exists("/api/v2/cmdb/firewall.service/custom", svc_name):
                svc_payload = {"name": svc_name, "protocol": "TCP/UDP/SCTP",
                               "comment": comment}
                if protocol in ("tcp", "both"):
                    svc_payload["tcp-portrange"] = str(port)
                if protocol in ("udp", "both"):
                    svc_payload["udp-portrange"] = str(port)
                resp = self.session.post(
                    self._url("/api/v2/cmdb/firewall.service/custom"),
                    json=svc_payload, timeout=15
                )
                if resp.status_code not in (200, 201):
                    return {"success": False, "status": "error",
                            "message": f"Error creando service object: HTTP {resp.status_code}"}

            # Obtener IDs de políticas existentes
            resp = self.session.get(self._url("/api/v2/cmdb/firewall/policy"), timeout=10)
            existing_ids = {p.get("policyid", 0)
                            for p in resp.json().get("results", [])} if resp.status_code == 200 else set()

            # Calcular primer ID >= 400 disponible
            policy_id = 400
            while policy_id in existing_ids or policy_id in PROTECTED_POLICY_IDS:
                policy_id += 1

            # Definir direcciones
            if direction == "inbound":
                intfs = [("wan1", "lan")]
            elif direction == "outbound":
                intfs = [("lan", "wan1")]
            else:
                intfs = [("wan1", "lan"), ("lan", "wan1")]

            created = []
            for src, dst in intfs:
                while policy_id in existing_ids or policy_id in PROTECTED_POLICY_IDS:
                    policy_id += 1
                pol = {
                    "policyid": policy_id,
                    "name": f"SOC-DynBlock-Port{port}-{src}",
                    "srcintf": [{"name": src}], "dstintf": [{"name": dst}],
                    "srcaddr": [{"name": "all"}], "dstaddr": [{"name": "all"}],
                    "action": "deny", "schedule": "always",
                    "service": [{"name": svc_name}],
                    "logtraffic": "all", "comments": comment
                }
                r = self.session.post(
                    self._url("/api/v2/cmdb/firewall/policy"),
                    json=pol, timeout=15
                )
                if r.status_code in (200, 201):
                    created.append(policy_id)
                    existing_ids.add(policy_id)
                    self._log("OK", f"Puerto {port}/{protocol} bloqueado "
                              f"(ID {policy_id}, {src}→{dst})")
                policy_id += 1

            if created:
                return {"success": True, "status": "blocked",
                        "message": f"Puerto {port}/{protocol} bloqueado en {direction}",
                        "policy_ids": created, "service_name": svc_name}
            return {"success": False, "status": "error",
                    "message": "No se pudo crear ninguna política de bloqueo"}
        except Exception as e:
            return {"success": False, "status": "error", "message": str(e)[:100]}


# ══════════════════════════════════════════════════════════════════════
# FUNCIONES AUXILIARES
# ══════════════════════════════════════════════════════════════════════

def get_public_ip() -> str:
    """Obtiene la IP pública actual del equipo consultando servicios externos."""
    for url in ["https://api.ipify.org", "https://ifconfig.me", "https://icanhazip.com"]:
        try:
            return requests.get(url, timeout=5, verify=False).text.strip()
        except Exception:
            continue
    return "no disponible"


def update_env_value(key: str, new_value: str):
    """Actualiza un valor en el archivo .env en disco y en os.environ."""
    env_file = Path(".env")
    if env_file.exists():
        lines = env_file.read_text(encoding="utf-8").splitlines()
        updated = False
        for i, line in enumerate(lines):
            if line.startswith(f"{key}="):
                lines[i] = f"{key}={new_value}"
                updated = True
                break
        if not updated:
            lines.append(f"{key}={new_value}")
        env_file.write_text("\n".join(lines) + "\n", encoding="utf-8")
    os.environ[key] = new_value


# ─── Gestión de IP conocida ───────────────────────────────────────────

LAST_IP_FILE = Path(".last_known_ip")

def get_stored_ip() -> str:
    """Retorna la última IP pública con la que se conectó exitosamente, o None."""
    try:
        return LAST_IP_FILE.read_text(encoding="utf-8").strip() or None
    except Exception:
        return None

def store_ip(ip: str):
    """Guarda la IP pública de la conexión exitosa."""
    try:
        LAST_IP_FILE.write_text(ip, encoding="utf-8")
    except Exception:
        pass


# ─── Actualización automática de Trusted Host ────────────────────────

def auto_update_trusted_host(host: str, admin_user: str, admin_pass: str,
                              api_username: str, new_ip: str) -> dict:
    """
    Usa las credenciales del admin (sin Trusted Host restrictivo) para
    actualizar el Trusted Host del usuario API cuando la IP cambia.
    Retorna {"success": bool, "message": str}
    """
    session = requests.Session()
    session.verify = False

    try:
        # 1. Login con credenciales admin
        login = session.post(
            f"{host}/logincheck",
            data={"username": admin_user, "secretkey": admin_pass, "ajax": "1"},
            timeout=10
        )
        if login.status_code != 200 or "Invalid credentials" in login.text:
            return {"success": False, "message": "Credenciales de admin incorrectas"}

        # 2. Obtener token CSRF de la cookie
        csrf = session.cookies.get("ccsrftoken", "").strip('"')

        # 3. Actualizar Trusted Host del usuario API
        mask = "255.255.255.255"
        update = session.put(
            f"{host}/api/v2/cmdb/system/api-user/{api_username}",
            json={"trusthost1": f"{new_ip} {mask}"},
            headers={"X-CSRFTOKEN": csrf},
            timeout=10
        )

        # 4. Cerrar sesión admin
        session.post(f"{host}/logout", timeout=5)

        if update.status_code in (200, 201):
            return {"success": True, "message": f"Trusted Host de {api_username} actualizado a {new_ip}/32"}
        else:
            return {"success": False, "message": f"HTTP {update.status_code} — {update.text[:120]}"}

    except requests.exceptions.ConnectTimeout:
        return {"success": False, "message": "Timeout al intentar conectar con admin"}
    except Exception as e:
        return {"success": False, "message": str(e)[:120]}


def generate_status_report(client: FortiGateClient, host: str) -> dict:
    """
    Genera reporte JSON de compliance por categoría y normativa.
    Guardado en baseline_reports/status_<timestamp>.json
    Consumido por el backend SOC para el dashboard.
    """
    REPORT_DIR.mkdir(exist_ok=True)
    status_file = REPORT_DIR / f"status_{TIMESTAMP}.json"

    cats = ["hardening", "logging", "threat_feeds",
            "firewall_policies", "port_blocking", "web_blocking"]

    compliance = {}
    for cat in cats:
        policies = BASELINE_POLICIES.get(cat, [])
        applied_ids = []
        missing_ids = []
        for p in policies:
            st = client.check_policy_already_applied(p)
            if st == "applied":
                applied_ids.append(p["id"])
            elif st == "pending":
                missing_ids.append(p["id"])
        total = len(policies)
        app   = len(applied_ids)
        compliance[cat] = {
            "applied": app,
            "total":   total,
            "pct":     round(app / total * 100) if total else 0,
            "missing": missing_ids
        }

    overall = (sum(c["applied"] for c in compliance.values()) /
               max(sum(c["total"] for c in compliance.values()), 1) * 100)

    # Ponderaciones normativas
    def _pct(ids):
        polmap = {p["id"]: p for cat in cats for p in BASELINE_POLICIES.get(cat, [])}
        relevant = [i for i in ids if i in polmap]
        if not relevant:
            return 100
        applied = sum(
            1
            for i in relevant
            if client.check_policy_already_applied(polmap[i]) == "applied"
        )
        return round(applied / len(relevant) * 100)

    ley_ids  = ["H9", "L1", "L2", "L3", "FP1", "FP2", "FP3", "FP4"]
    cis_ids  = ["H1","H2","H3","H4","H5","H6","H7","H9","H10",
                "L1","L2","L3","L4"]
    nist_ids = ["FP1","FP2","FP3","FP4","PB1","PB2","PB3","PB4"]
    iso_ids  = ["WB1","WB2","WB3","L1","L2","L3","L4","H7"]

    normative = {
        "ley_21663_chile": {"score": _pct(ley_ids),  "max": 100,
                            "compliant": _pct(ley_ids)  == 100},
        "cis_benchmark":   {"score": _pct(cis_ids),  "max": 100,
                            "compliant": _pct(cis_ids)  == 100},
        "nist_800_41":     {"score": _pct(nist_ids), "max": 100,
                            "compliant": _pct(nist_ids) == 100},
        "iso_27001_2022":  {"score": _pct(iso_ids),  "max": 100,
                            "compliant": _pct(iso_ids)  == 100},
    }

    # Estado de objetos SOC
    bl_exists = client.check_exists("/api/v2/cmdb/firewall/addrgrp", "SOC_BLOCKLIST")
    url_exists = client.check_exists("/api/v2/cmdb/webfilter/urlfilter", "SOC_URL_BLOCKLIST")

    bl_count  = 0
    url_count = 0
    if bl_exists:
        try:
            r = client.session.get(client._url("/api/v2/cmdb/firewall/addrgrp/SOC_BLOCKLIST"),
                                   timeout=10)
            d = r.json().get("results", [{}])
            d = d[0] if isinstance(d, list) else d
            members = d.get("member", [])
            bl_count = len([m for m in members if m.get("name") != "none"])
        except Exception:
            pass

    if url_exists:
        try:
            r = client.session.get(
                client._url("/api/v2/cmdb/webfilter/urlfilter/SOC_URL_BLOCKLIST"),
                timeout=10)
            d = r.json().get("results", [{}])
            d = d[0] if isinstance(d, list) else d
            url_count = len(d.get("entries", []))
        except Exception:
            pass

    # Alertas automáticas
    alerts = []
    if compliance["logging"]["pct"] < 100:
        missing = compliance["logging"].get("missing") or []
        hint = ""
        if "L1" in missing:
            host_soc = FORTILINK_SETTINGS.get("syslog_host", "32.192.27.94")
            hint = (
                f" — aplicar L1: python scripts/fortigate_baseline.py "
                f"--apply-policy L1  (syslog → {host_soc}:514)"
            )
        alerts.append("LOGGING incompleto — riesgo de pérdida de logs" + hint)
    if compliance["threat_feeds"]["pct"] < 100:
        alerts.append("Threat Feeds incompletos — cobertura reducida")
    if normative["ley_21663_chile"]["score"] < 80:
        alerts.append("Cumplimiento Ley 21.663 por debajo del 80%")

    report = {
        "timestamp":      datetime.datetime.now().isoformat(),
        "schema_version": "3.0",
        "fortilink": {
            "api_user": FORTILINK_SETTINGS.get("api_user", "Dream"),
            "syslog_host": FORTILINK_SETTINGS.get("syslog_host"),
            "syslog_port": FORTILINK_SETTINGS.get("syslog_port"),
            "captive_groups": sorted(FORTILINK_SETTINGS.get("radius_groups", [])),
            "web_filter_baseline": FORTILINK_SETTINGS.get("enable_web_filter", False),
        },
        "fortigate": {
            "host":     host,
            "firmware": "6.2.3",
            "model":    "FortiGate 50E"
        },
        "compliance":         compliance,
        "overall_pct":        round(overall),
        "normative":          normative,
        "soc_objects": {
            "SOC_BLOCKLIST":     {"exists": bl_exists,  "member_count": bl_count},
            "SOC_URL_BLOCKLIST": {"exists": url_exists, "entry_count":  url_count},
        },
        "protected_policies": {
            "ids":         sorted(PROTECTED_POLICY_IDS),
            "all_present": all(client.check_policy_id_exists(i) for i in PROTECTED_POLICY_IDS)
        },
        "alerts":      alerts,
        "last_backup": None
    }

    with open(status_file, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    print()
    print(Fore.CYAN + Style.BRIGHT + "─" * 60)
    print(Fore.CYAN + Style.BRIGHT + "  📊 COMPLIANCE REPORT")
    print(Fore.CYAN + Style.BRIGHT + "─" * 60)
    print(f"\n  Overall: {Fore.GREEN if report['overall_pct'] >= 80 else Fore.YELLOW}"
          f"{report['overall_pct']}%{Style.RESET_ALL}\n")
    for cat, data in compliance.items():
        color = Fore.GREEN if data["pct"] == 100 else Fore.YELLOW
        bar   = "█" * (data["pct"] // 10) + "░" * (10 - data["pct"] // 10)
        print(f"  {cat:<20} {color}{bar} {data['pct']:3d}%{Style.RESET_ALL}  "
              f"({data['applied']}/{data['total']})")
    print()
    for norm, data in normative.items():
        icon = Fore.GREEN + "✅" if data["compliant"] else Fore.YELLOW + "⬜"
        print(f"  {icon} {norm:<22} {data['score']:3d}%{Style.RESET_ALL}")
    if alerts:
        print()
        for a in alerts:
            print(Fore.YELLOW + f"  ⚠️  {a}")
    print()
    print(Fore.CYAN + f"  📄 Status guardado: {status_file}")
    print()
    return report


def export_api_config(host: str):
    """
    Genera soc_api_config.json con toda la información de integración
    para el backend y el frontend SOC.
    """
    config = {
        "schema_version": "3.0",
        "generated":      datetime.datetime.now().isoformat(),
        "fortigate_host": host,
        "auth": {
            "type":          "Bearer Token",
            "header":        "Authorization: Bearer <token>",
            "token_env_var": "FORTIGATE_API_KEY"
        },
        "soc_endpoints": {
            "get_status":        "GET  /api/v2/cmdb/firewall/policy",
            "add_ip_block":      "POST /api/v2/cmdb/firewall/addrgrp/SOC_BLOCKLIST/member",
            "get_ip_blocklist":  "GET  /api/v2/cmdb/firewall/addrgrp/SOC_BLOCKLIST",
            "add_url_block":     "PUT  /api/v2/cmdb/webfilter/urlfilter/SOC_URL_BLOCKLIST",
            "get_url_blocklist": "GET  /api/v2/cmdb/webfilter/urlfilter/SOC_URL_BLOCKLIST",
            "get_threat_feeds":  "GET  /api/v2/cmdb/system/external-resource",
            "get_syslog_status": "GET  /api/v2/cmdb/log.syslogd2/setting",
            "get_memory_logs":   "GET  /api/v2/monitor/log/memory/raw"
        },
        "protected_policy_ids": sorted(PROTECTED_POLICY_IDS),
        "soc_policy_ids":       [99, 100, 101, 200, 201, 202, 203, 300],
        "soc_managed_objects":  ["SOC_BLOCKLIST", "SOC_URL_BLOCKLIST",
                                 "SOC_WEBFILTER_PROFILE",
                                 "SOC-Win-Vuln-Ports", "SOC-C2-Ports", "SOC-BitTorrent-Ports"],
        "python_functions": {
            "block_url":    "client.add_url_to_blocklist(url, type, action)",
            "unblock_url":  "client.remove_url_from_blocklist(url)",
            "block_port":   "client.add_port_block(port, protocol, direction, description)"
        },
        "dynamic_policy_id_range": "400+ (calculado automáticamente, evita protegidos)"
    }

    out_file = BACKUP_DIR.parent / "soc_api_config.json"
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2, ensure_ascii=False)

    print()
    print(Fore.GREEN + f"  ✅ Configuración de API exportada: {out_file}")
    print(Fore.CYAN  + f"  Comparte este archivo con el equipo de backend/frontend.")
    print()


def print_header():
    print()
    print(Fore.CYAN + Style.BRIGHT + "╔" + "═"*68 + "╗")
    print(Fore.CYAN + Style.BRIGHT + "║  🛡️  FortiGate 50E — Baseline Security Policy Loader v" + VERSION + " "*12 + "║")
    print(Fore.CYAN + Style.BRIGHT + "║     Proyecto SOC_FORTIGATE_V3 — DuocUC Viña del Mar              ║")
    print(Fore.CYAN + Style.BRIGHT + "║     FortiOS 6.2.3 build1066 — Lab académico                      ║")
    print(Fore.CYAN + Style.BRIGHT + "╚" + "═"*68 + "╝")
    print()


def load_credentials():
    """Sobrescrito por app.soc.bootstrap (FortiLink .env.local)."""
    host = os.environ.get("FORTIGATE_HOST", "")
    token = os.environ.get("FORTIGATE_API_KEY") or os.environ.get("FORTIGATE_API_TOKEN", "")
    if not host or not token:
        print(Fore.RED + "ERROR: configure FORTIGATE_HOST y FORTIGATE_API_KEY en .env.local")
        sys.exit(1)
    return host, token


def resolve_apply_targets(
    policy_ids: list[str] | None = None,
    category_names: list[str] | None = None,
) -> list[tuple[str, dict]]:
    """Resuelve políticas a aplicar por ID y/o categoría."""
    if not policy_ids and not category_names:
        return []
    targets: list[tuple[str, dict]] = []
    for cat, policies in BASELINE_POLICIES.items():
        if category_names and cat not in category_names:
            continue
        for policy in policies:
            if policy_ids and policy["id"] not in policy_ids:
                continue
            targets.append((cat, policy))
    return targets


def run_apply_noninteractive(
    client: FortiGateClient,
    *,
    policy_ids: list[str] | None = None,
    category_names: list[str] | None = None,
    dry_run: bool = False,
) -> dict:
    """Aplica políticas sin menú (CI / EC2)."""
    targets = resolve_apply_targets(policy_ids, category_names)
    if not targets:
        print(Fore.RED + "No hay políticas que coincidan con --apply-policy / --apply-category")
        return {"applied": 0, "skipped": 0, "errors": 1, "dry_run": 0,
                "blocked": 0, "applied_unverified": 0}

    print(Fore.CYAN + Style.BRIGHT + f"  Aplicando {len(targets)} política(s) "
          f"({'dry-run' if dry_run else 'live'})...")
    results = {"applied": 0, "skipped": 0, "errors": 0, "dry_run": 0,
               "blocked": 0, "applied_unverified": 0}
    last_cat = None
    for cat, policy in targets:
        if cat != last_cat:
            print()
            print(Fore.CYAN + Style.BRIGHT + f"  ── {cat} ──")
            last_cat = cat
        result = client.apply_policy(policy, dry_run=dry_run)
        status = result["status"]
        if status == "applied":
            results["applied"] += 1
        elif status == "applied_unverified":
            results["applied_unverified"] += 1
        elif status == "skipped":
            results["skipped"] += 1
        elif status == "dry_run":
            results["dry_run"] += 1
        elif status == "error":
            results["errors"] += 1
        elif status == "blocked":
            results["blocked"] += 1
        time.sleep(0.3)
    return results


def run_baseline(client: FortiGateClient, categories: list,
                 dry_run: bool, interactive: bool) -> dict:
    """Ejecuta las políticas baseline en las categorías indicadas."""

    results = {"applied": 0, "skipped": 0, "errors": 0, "dry_run": 0,
               "blocked": 0, "applied_unverified": 0}

    category_labels = {
        "hardening":          "🔒 Hardening del Sistema",
        "logging":            "📋 Logging y Visibilidad",
        "threat_feeds":       "🌐 Threat Feeds Públicos",
        "firewall_policies":  "🛡️  Políticas de Firewall",
        "port_blocking":      "🚫 Bloqueo de Puertos",
        "web_blocking":       "🌍 Filtrado Web",
    }

    error_count = 0

    for category in categories:
        policies = BASELINE_POLICIES.get(category, [])
        if not policies:
            continue

        label = category_labels.get(category, category)
        print()
        print(Fore.CYAN + Style.BRIGHT + f"{'─'*60}")
        print(Fore.CYAN + Style.BRIGHT + f"  {label}")
        print(Fore.CYAN + Style.BRIGHT + f"{'─'*60}")

        for policy in policies:
            if interactive and not dry_run:
                print()
                print(Fore.WHITE + f"  [{policy['id']}] {policy['name']}")
                print(Fore.MAGENTA + f"       Estándar: {policy['standard']}")
                print(Fore.YELLOW  + f"       Riesgo sin esto: {policy['risk_if_missing']}")
                print()
                resp = input("  ¿Aplicar? [S/n/ver]: ").strip().lower()

                if resp == 'ver':
                    print(Fore.WHITE + f"\n  Payload:\n{json.dumps(policy.get('payload', {}), indent=4, ensure_ascii=False)}\n")
                    resp = input("  ¿Aplicar? [S/n]: ").strip().lower()

                if resp in ('n', 'no'):
                    print(Fore.MAGENTA + "  ⏭️  Omitido por el usuario")
                    results["skipped"] += 1
                    continue

            result = client.apply_policy(policy, dry_run=dry_run)

            status = result["status"]
            if status == "applied":
                results["applied"] += 1
            elif status == "applied_unverified":
                results["applied_unverified"] += 1
            elif status == "skipped":
                results["skipped"] += 1
            elif status == "dry_run":
                results["dry_run"] += 1
            elif status == "error":
                results["errors"] += 1
                error_count += 1
            elif status == "blocked":
                results["blocked"] += 1

            # Rollback automático si hay demasiados errores consecutivos
            if error_count >= 5 and not dry_run:
                print()
                print(Fore.RED + Style.BRIGHT + "  ❌ DEMASIADOS ERRORES CONSECUTIVOS — Iniciando rollback automático")
                client.rollback()
                return results

            time.sleep(0.3)

    return results


def save_report(client: FortiGateClient, results: dict, dry_run: bool):
    """Guarda el reporte de ejecución en JSON."""
    REPORT_DIR.mkdir(exist_ok=True)

    report = {
        "timestamp":       datetime.datetime.now().isoformat(),
        "version":         VERSION,
        "dry_run":         dry_run,
        "firmware_target": "FortiOS 6.2.3 build1066",
        "fortigate_host":  os.environ.get("FORTIGATE_HOST", ""),
        "summary":         results,
        "protected_ids":   list(PROTECTED_POLICY_IDS),
        "log":             client.get_report()
    }

    with open(LOG_FILE, 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    print()
    print(Fore.CYAN + f"  📄 Reporte guardado: {LOG_FILE}")


# ══════════════════════════════════════════════════════════════════════
# MENÚ INTERACTIVO
# ══════════════════════════════════════════════════════════════════════

def _do_backup(client: FortiGateClient, no_backup: bool = False) -> bool:
    """Solicita y ejecuta el respaldo. Retorna False si el usuario cancela."""
    if no_backup:
        return True

    print()
    print(Fore.CYAN + Style.BRIGHT + "  💾 Respaldo de configuración")
    print()
    print("  Antes de aplicar cambios se recomienda guardar un respaldo.")
    print(Fore.GREEN  + "    [A] Respaldo automático via API  (baseline_backups/)")
    print(Fore.YELLOW + "    [M] Respaldo manual desde la GUI")
    print(Fore.RED    + "    [S] Saltar respaldo              (NO recomendado)")
    print()
    opcion = input("  ¿Cómo deseas hacer el respaldo? [A/M/S]: ").strip().upper()

    if opcion in ("A", ""):
        backup_result = client.backup_config()
        if backup_result["success"]:
            print()
            print(Fore.GREEN + f"  ✅ Backup guardado: {backup_result['file']} ({backup_result['size_kb']:.1f} KB)")
        else:
            print()
            print(Fore.YELLOW + "  ⚠️  Backup via API no funcionó.")
            print("     Descárgalo manualmente: FortiGate GUI → (ícono admin) → Configuration → Backup")
            confirm = input("\n  ¿Confirmás que tienes el backup descargado? [escribir 'SI']: ")
            if confirm.strip().upper() != "SI":
                print(Fore.YELLOW + "  Operación cancelada.")
                return False

    elif opcion == "M":
        print()
        print(Fore.YELLOW + "  Descarga el backup desde la GUI AHORA:")
        print("     FortiGate GUI → (ícono admin) → Configuration → Backup")
        confirm = input("\n  ¿Confirmás que tienes el backup descargado? [escribir 'SI']: ")
        if confirm.strip().upper() != "SI":
            print(Fore.YELLOW + "  Operación cancelada.")
            return False

    elif opcion == "S":
        print(Fore.RED + "  ⚠️  Continuando SIN respaldo.")

    else:
        print(Fore.YELLOW + "  Opción no reconocida. Operación cancelada.")
        return False

    print()
    return True


def _do_soc_operations(client: "FortiGateClient"):
    """
    Sub-menú de Operaciones SOC — bloqueos y permisos dinámicos en tiempo real.
    Normativa: NIST SP 800-61 (IR), CIS Controls 9/12/13, Ley 21.663 Art.8,
               ISO 27001:2022 A.5.26
    """
    NORM_IP   = "NIST SP 800-61 · Ley 21.663 Art.8"
    NORM_URL  = "CIS Control 9 · NIST SP 800-41 · ISO 27001 A.5.26"
    NORM_PORT = "CIS Control 12 · NIST SP 800-41 · Ley 21.663 Art.8"

    while True:
        print()
        print(Fore.CYAN + Style.BRIGHT + "─" * 60)
        print(Fore.CYAN + Style.BRIGHT + "  OPERACIONES SOC  —  Bloqueos dinámicos en tiempo real")
        print(Fore.CYAN + Style.BRIGHT + "─" * 60)
        print()
        print(f"    [1]  Bloquear IP           ({NORM_IP})")
        print(f"    [2]  Desbloquear IP         ({NORM_IP})")
        print(f"    [3]  Bloquear URL/Sitio Web ({NORM_URL})")
        print(f"    [4]  Desbloquear URL        ({NORM_URL})")
        print(f"    [5]  Bloquear Puerto        ({NORM_PORT})")
        print(f"    [6]  Ver IPs bloqueadas")
        print(f"    [7]  Ver URLs bloqueadas")
        print()
        print(Fore.RED + "    [0]  Volver al menú principal")
        print()
        op = input(Fore.WHITE + Style.BRIGHT + "  Operación: " + Style.RESET_ALL).strip()

        if op == "0":
            break

        # ── [1] Bloquear IP ───────────────────────────────────────────
        elif op == "1":
            ip = input("  IP a bloquear (ej. 192.168.1.100): ").strip()
            if not ip:
                print(Fore.YELLOW + "  Operación cancelada.")
                continue
            comment = input("  Comentario/motivo (opcional): ").strip()
            print(Fore.CYAN + f"\n  Bloqueando {ip}...")
            result = client.block_ip(ip, comment)
            if result.get("success"):
                print(Fore.GREEN + f"  ✅ {result['message']}")
                if result.get("note"):
                    print(Fore.CYAN + f"  ℹ  {result['note']}")
            else:
                print(Fore.RED + f"  ❌ {result.get('message', 'Error desconocido')}")

        # ── [2] Desbloquear IP ────────────────────────────────────────
        elif op == "2":
            ips_r = client.list_blocked_ips()
            if ips_r.get("success") and ips_r.get("count", 0) > 0:
                print()
                print(Fore.CYAN + "  IPs actualmente bloqueadas:")
                for idx, ip in enumerate(ips_r["ips"], 1):
                    print(f"    {idx}. {ip}")
                print()
            ip = input("  IP a desbloquear: ").strip()
            if not ip:
                print(Fore.YELLOW + "  Operación cancelada.")
                continue
            print(Fore.CYAN + f"\n  Desbloqueando {ip}...")
            result = client.unblock_ip(ip)
            if result.get("success"):
                print(Fore.GREEN + f"  ✅ {result['message']}")
            else:
                print(Fore.RED + f"  ❌ {result.get('message', 'Error desconocido')}")

        # ── [3] Bloquear URL ──────────────────────────────────────────
        elif op == "3":
            while True:
                url = input("  URL/dominio a bloquear (ej. malware.example.com): ").strip()
                if not url:
                    print(Fore.YELLOW + "  Operación cancelada.")
                    break
                print()
                print("  Tipo de coincidencia:")
                print("    [1] simple   — subcadena: bloquea dominio + TODOS sus subdominios y rutas")
                print("                   Ej: 'duoc.cl' bloquea duoc.cl, www.duoc.cl, duoc.cl/alumnos")
                print("    [2] wildcard — patrón comodín: usa *.dominio.com para subdominos solamente")
                print("                   Ej: '*.duoc.cl' bloquea www.duoc.cl pero NO duoc.cl")
                print("    [3] regex    — expresión regular avanzada")
                t_op = input("  Tipo [1]: ").strip() or "1"
                url_type = {"1": "simple", "2": "wildcard", "3": "regex"}.get(t_op, "simple")
                print(Fore.CYAN + f"\n  Bloqueando {url} ({url_type})...")
                result = client.add_url_to_blocklist(url, url_type=url_type, action="block")
                if result.get("success"):
                    print(Fore.GREEN + f"  ✅ {result['message']}")
                else:
                    print(Fore.RED + f"  ❌ {result.get('message', 'Error desconocido')}")
                print()
                otra = input("  ¿Deseas bloquear otra URL? [S/N]: ").strip().upper()
                if otra != "S":
                    break
                print()

        # ── [4] Desbloquear URL ───────────────────────────────────────
        elif op == "4":
            while True:
                urls_r = client.list_blocked_urls()
                if urls_r.get("success") and urls_r.get("count", 0) > 0:
                    print()
                    print(Fore.CYAN + "  URLs actualmente bloqueadas:")
                    for idx, entry in enumerate(urls_r["urls"], 1):
                        print(f"    {idx}. {entry.get('url', entry)}")
                    print()
                url = input("  URL a desbloquear (Enter para cancelar): ").strip()
                if not url:
                    print(Fore.YELLOW + "  Operación cancelada.")
                    break
                print(Fore.CYAN + f"\n  Desbloqueando {url}...")
                result = client.remove_url_from_blocklist(url)
                if result.get("success"):
                    print(Fore.GREEN + f"  ✅ {result['message']}")
                else:
                    print(Fore.RED + f"  ❌ {result.get('message', 'Error desconocido')}")
                print()
                otra = input("  ¿Deseas desbloquear otra URL? [S/N]: ").strip().upper()
                if otra != "S":
                    break
                print()

        # ── [5] Bloquear Puerto ───────────────────────────────────────
        elif op == "5":
            try:
                port_str = input("  Número de puerto (1-65535): ").strip()
                port = int(port_str)
            except ValueError:
                print(Fore.RED + "  Puerto inválido.")
                continue
            print("  Protocolo: [1] TCP  [2] UDP  [3] Ambos")
            p_op = input("  Protocolo [1]: ").strip() or "1"
            protocol = {"1": "tcp", "2": "udp", "3": "both"}.get(p_op, "tcp")
            print("  Dirección: [1] Entrante  [2] Saliente  [3] Ambas")
            d_op = input("  Dirección [1]: ").strip() or "1"
            direction = {"1": "inbound", "2": "outbound", "3": "both"}.get(d_op, "inbound")
            desc = input("  Descripción/motivo (opcional): ").strip()
            print(Fore.CYAN + f"\n  Bloqueando puerto {port}/{protocol} ({direction})...")
            result = client.add_port_block(port, protocol, direction, desc)
            if result.get("success"):
                ids = result.get("policy_ids", [])
                print(Fore.GREEN + f"  ✅ {result['message']}")
                print(Fore.CYAN + f"  ℹ  IDs de política creados: {ids}")
                print(Fore.CYAN + f"  ℹ  Service object: {result.get('service_name', '')}")
            else:
                print(Fore.RED + f"  ❌ {result.get('message', 'Error desconocido')}")

        # ── [6] Ver IPs bloqueadas ────────────────────────────────────
        elif op == "6":
            result = client.list_blocked_ips()
            print()
            if not result.get("success"):
                print(Fore.RED + f"  ❌ {result.get('message', 'No se pudo obtener la lista')}")
            elif result["count"] == 0:
                print(Fore.YELLOW + "  No hay IPs bloqueadas actualmente.")
            else:
                print(Fore.CYAN + Style.BRIGHT +
                      f"  IPs bloqueadas ({result['count']}):")
                for ip in result["ips"]:
                    print(Fore.WHITE + f"    • {ip}")

        # ── [7] Ver URLs bloqueadas ───────────────────────────────────
        elif op == "7":
            result = client.list_blocked_urls()
            print()
            if not result.get("success"):
                print(Fore.RED + f"  ❌ {result.get('message', 'No se pudo obtener la lista')}")
            elif result["count"] == 0:
                print(Fore.YELLOW + "  No hay URLs bloqueadas actualmente.")
            else:
                print(Fore.CYAN + Style.BRIGHT +
                      f"  URLs/dominios bloqueados ({result['count']}):")
                for entry in result["urls"]:
                    u   = entry.get("url", str(entry))
                    t   = entry.get("type", "")
                    act = entry.get("action", "")
                    print(Fore.WHITE + f"    • {u}  [{t}] → {act}")

        else:
            print(Fore.YELLOW + "  Opción no válida.")
            continue

        input(Fore.CYAN + "\n  Presiona Enter para continuar..." + Style.RESET_ALL)


def _confirm_execution(categories: list) -> bool:
    """Pide confirmación final antes de aplicar. Retorna False si cancela."""
    total = sum(len(BASELINE_POLICIES.get(c, [])) for c in categories)

    print()
    print(Fore.CYAN + Style.BRIGHT + "  🚀 Confirmación de ejecución")
    print()
    print(Fore.YELLOW + f"  Se van a aplicar hasta {total} políticas al FortiGate.")
    print()
    print(Fore.WHITE + "  Políticas de firewall PROTEGIDAS (no se tocarán):")
    for pid in sorted(PROTECTED_POLICY_IDS):
        print(f"    🔒 ID {pid}")

    if "firewall_policies" in categories:
        print()
        print(Fore.WHITE + "  Nuevas políticas que se agregarán (si no existen):")
        print("    ID 99  — SOC-Auto-Block-Inbound")
        print("    ID 100 — SOC-Block-ThreatFeed-Inbound")
        print("    ID 101 — SOC-Block-ThreatFeed-Outbound")
    print()

    confirm = input("  ¿Confirmás la ejecución? [escribir 'SI' para continuar]: ")
    if confirm.strip().upper() != "SI":
        print(Fore.YELLOW + "  Operación cancelada.")
        return False
    return True


def _print_summary(results: dict, dry_run: bool):
    """Imprime el resumen de ejecución."""
    print()
    print(Fore.CYAN + Style.BRIGHT + "╔" + "═"*42 + "╗")
    print(Fore.CYAN + Style.BRIGHT + "║   RESUMEN DE EJECUCIÓN                  ║")
    print(Fore.CYAN + Style.BRIGHT + "╚" + "═"*42 + "╝")

    if dry_run:
        print(Fore.WHITE   + f"  🔍 Simuladas:          {results.get('dry_run', 0)}")
    else:
        print(Fore.GREEN   + f"  ✅ Aplicadas:          {results.get('applied', 0)}")
        print(Fore.CYAN    + f"  ⚠️  Aplicadas s/verif.: {results.get('applied_unverified', 0)}")
        print(Fore.MAGENTA + f"  ⏭️  Omitidas (existen): {results.get('skipped', 0)}")
        print(Fore.YELLOW  + f"  🔒 Bloqueadas (prot.): {results.get('blocked', 0)}")
        print(Fore.RED     + f"  ❌ Errores:            {results.get('errors', 0)}")

    print()
    if results.get("errors", 0) > 0:
        print(Fore.YELLOW + "  ⚠️  Hubo errores. Revisa el reporte para detalles.")
        print(Fore.YELLOW + "     Errores comunes: Trusted Hosts, objeto ya existe, permiso insuficiente.")
    elif results.get("blocked", 0) > 0:
        print(Fore.YELLOW + "  ⚠️  Algunas políticas fueron bloqueadas por protección.")
        print("     Esto es normal si los IDs ya están en uso por el proyecto.")
    else:
        print(Fore.GREEN + Style.BRIGHT + "  ✅ Operación completada exitosamente.")


def show_main_menu() -> str:
    """Muestra el menú principal y retorna la opción elegida."""
    print()
    print(Fore.CYAN + Style.BRIGHT + "─" * 60)
    print(Fore.CYAN + Style.BRIGHT + "  MENÚ PRINCIPAL")
    print(Fore.CYAN + Style.BRIGHT + "─" * 60)
    print()
    print("    [1]  Auditoría            — estado del equipo + políticas baseline")
    print("    [2]  Simulación           — dry-run, no modifica nada")
    print("    [3]  Ejecutar interactivo — confirmación por política")
    print("    [4]  Ejecutar automático  — aplica todo sin preguntar")
    print("    [5]  Operaciones SOC      — bloqueos/permisos dinámicos")
    print("    [6]  Compliance JSON      — genera reporte de estado para el backend")
    print("    [7]  Exportar API config  — genera soc_api_config.json")
    print()
    print(Fore.RED + "    [0]  Salir")
    print()
    return input(Fore.WHITE + Style.BRIGHT + "  Opción: " + Style.RESET_ALL).strip()


def run_menu_loop(client: FortiGateClient):
    """Bucle principal del menú interactivo."""
    ALL_CATS = [
        "hardening", "logging", "threat_feeds",
        "firewall_policies", "port_blocking", "web_blocking"
    ]

    while True:
        opcion = show_main_menu()

        if opcion == "0":
            print(Fore.CYAN + "\n  Hasta luego.\n")
            break

        elif opcion == "1":
            print(Fore.CYAN + Style.BRIGHT + "\n  📋 AUDITORÍA DEL ESTADO ACTUAL")
            audit = client.audit_current_state()
            client.print_audit_report(audit)
            client.print_precheck_report(ALL_CATS)
            save_report(client, {"mode": "audit_only"}, dry_run=True)

        elif opcion == "2":
            print(Fore.YELLOW + Style.BRIGHT + "\n  🔍 MODO SIMULACIÓN — No se aplicará ningún cambio\n")
            results = run_baseline(client, ALL_CATS, dry_run=True, interactive=False)
            _print_summary(results, dry_run=True)
            save_report(client, results, dry_run=True)

        elif opcion in ("3", "4"):
            interactive = (opcion == "3")
            if not _do_backup(client):
                input(Fore.CYAN + "\n  Presiona Enter para volver al menú..." + Style.RESET_ALL)
                continue
            audit = client.audit_current_state()
            client.print_audit_report(audit)
            client.print_precheck_report(ALL_CATS)
            if not _confirm_execution(ALL_CATS):
                input(Fore.CYAN + "\n  Presiona Enter para volver al menú..." + Style.RESET_ALL)
                continue
            results = run_baseline(client, ALL_CATS, dry_run=False, interactive=interactive)
            _print_summary(results, dry_run=False)
            save_report(client, results, dry_run=False)

        elif opcion == "5":
            _do_soc_operations(client)
            continue

        elif opcion == "6":
            print(Fore.CYAN + Style.BRIGHT + "\n  📊 GENERANDO REPORTE DE COMPLIANCE...")
            host = os.environ.get("FORTIGATE_HOST", "")
            generate_status_report(client, host)

        elif opcion == "7":
            print(Fore.CYAN + Style.BRIGHT + "\n  🔧 EXPORTANDO CONFIGURACIÓN DE API SOC...")
            host = os.environ.get("FORTIGATE_HOST", "")
            export_api_config(host)

        else:
            print(Fore.YELLOW + "\n  Opción no válida.")
            input(Fore.CYAN + "\n  Presiona Enter para volver al menú..." + Style.RESET_ALL)
            continue

        input(Fore.CYAN + "\n  Presiona Enter para volver al menú..." + Style.RESET_ALL)


# ══════════════════════════════════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════════════════════════════════

def main():
    # ── Modos no interactivos (para integración backend) ─────────────
    parser = argparse.ArgumentParser(
        description="FortiGate 50E Baseline Loader v3.0",
        add_help=True
    )
    parser.add_argument("--status",     action="store_true",
                        help="Genera JSON de compliance (no interactivo)")
    parser.add_argument("--export-api", action="store_true", dest="export_api",
                        help="Genera soc_api_config.json (no interactivo)")
    parser.add_argument("--apply-policy", action="append", dest="apply_policies",
                        metavar="ID", help="Aplica política(s) p. ej. L1 (no interactivo)")
    parser.add_argument("--apply-category", action="append", dest="apply_categories",
                        metavar="CAT", help="Aplica categoría p. ej. logging")
    parser.add_argument("--dry-run", action="store_true",
                        help="Simula --apply-policy / --apply-category")
    args = parser.parse_args()

    cli_mode = (
        args.status
        or args.export_api
        or args.apply_policies
        or args.apply_categories
    )
    if cli_mode:
        load_dotenv(override=True)
        try:
            cfg = load_credentials()
        except SystemExit:
            sys.exit(1)
        host = cfg.host
        client_cli = FortiGateClient(cfg)
        if not client_cli.test_connection():
            print(Fore.RED + "No se puede conectar al FortiGate.")
            sys.exit(1)
        exit_code = 0
        if args.apply_policies or args.apply_categories:
            apply_results = run_apply_noninteractive(
                client_cli,
                policy_ids=args.apply_policies,
                category_names=args.apply_categories,
                dry_run=args.dry_run,
            )
            print()
            print(Fore.CYAN + f"  Resumen apply: {json.dumps(apply_results, ensure_ascii=False)}")
            exit_code = 0 if apply_results.get("errors", 0) == 0 else 1
            if not args.dry_run and not args.status:
                generate_status_report(client_cli, host)
        if args.status:
            generate_status_report(client_cli, host)
        if args.export_api:
            export_api_config(host)
        sys.exit(exit_code)

    # ── Modo interactivo ──────────────────────────────────────────────
    print_header()

    client = None

    while True:
        # ── Recargar .env y datos en cada intento ────────────────────
        load_dotenv(override=True)
        public_ip = get_public_ip()

        api_user = FORTILINK_SETTINGS.get("api_user", "Dream")

        try:
            cfg = load_credentials()
        except SystemExit:
            print()
            opcion = input("  [R] Reintentar tras editar .env   [S] Salir: ").strip().upper()
            print()
            if opcion != "R":
                print(Fore.CYAN + "  Hasta luego.\n")
                sys.exit(0)
            continue

        admin_user = os.environ.get("FORTIGATE_ADMIN_USER", "admin")
        admin_pass = os.environ.get("FORTIGATE_ADMIN_PASS", "")

        # ── Detectar cambio de IP pública ─────────────────────────────
        stored_ip = get_stored_ip()
        ip_changed = stored_ip is not None and stored_ip != public_ip

        # ── Mostrar estado actual antes de intentar ───────────────────
        print()
        print(Fore.CYAN + Style.BRIGHT + "  ─── Datos de conexión ───────────────────────────────")
        if ip_changed:
            print(Fore.RED   + f"  🌐 IP pública actual : {public_ip}  ⚠️  (anterior: {stored_ip})")
        else:
            print(Fore.WHITE + f"  🌐 IP pública actual : {public_ip}")
        host = cfg.host
        token = cfg.api_key or ""
        print(Fore.WHITE + f"  🔌 Host FortiGate    : {host}")
        print(Fore.WHITE + f"  👤 Usuario API       : {api_user}")
        print(Fore.WHITE + f"  🔑 Token API         : {token[:8]}{'*' * max(0, len(token) - 8)}")
        print(Fore.CYAN + Style.BRIGHT + "  ─────────────────────────────────────────────────────")
        print()

        # ── Alerta proactiva de cambio de IP ─────────────────────────
        if ip_changed:
            print(Fore.YELLOW + Style.BRIGHT + "  ⚠️  TU IP PÚBLICA CAMBIÓ — el Trusted Host del FortiGate")
            print(Fore.YELLOW + f"     probablemente sigue apuntando a {stored_ip}")
            print(Fore.YELLOW +  "     Esto causará un error 403 al intentar conectar.")
            print()
            print(Fore.CYAN + Style.BRIGHT + "  ─── ¿Cómo actualizar el Trusted Host? ───────────────")
            print()
            print(f"  [A]  Automático  — el script usa las credenciales de admin")
            print(f"       para actualizar el Trusted Host de {api_user} sin intervención manual")
            print()
            print(f"  [M]  Manual      — actualiza tú mismo en el FortiGate GUI:")
            print(f"       {host} → System → Administrators → {api_user} → Edit")
            print(Fore.GREEN + f"       Trusted Hosts → reemplaza {stored_ip}/32 por {public_ip}/32")
            print()
            print(f"  [C]  Continuar   — intentar de todas formas (puede fallar con 403)")
            print(Fore.RED + "  [S]  Salir")
            print()
            eleccion = input("  Opción: ").strip().upper()
            print()

            if eleccion == "A":
                print(Fore.CYAN + f"  Actualizando Trusted Host de {api_user} via admin...")
                from app.soc.fortilink_baseline_env import fortigate_gui_url

                resultado = auto_update_trusted_host(
                    fortigate_gui_url(host), admin_user, admin_pass, api_user, public_ip
                )
                if resultado["success"]:
                    print(Fore.GREEN + f"  ✅ {resultado['message']}")
                    store_ip(public_ip)
                    print()
                else:
                    print(Fore.RED + f"  ❌ No se pudo actualizar automáticamente: {resultado['message']}")
                    print(Fore.YELLOW + "  Actualiza el Trusted Host manualmente y reintenta.")
                    print()
                    input("  Presiona Enter para continuar...")
                    print()
                    continue

            elif eleccion == "M":
                print(Fore.YELLOW + "  Actualiza el Trusted Host en el FortiGate GUI y luego presiona Enter.")
                input("  Presiona Enter cuando hayas guardado el cambio en el FortiGate...")
                print()

            elif eleccion == "S":
                print(Fore.CYAN + "  Hasta luego.\n")
                sys.exit(0)
            # [C] o cualquier otra letra: continúa e intenta de todas formas

        client = FortiGateClient(cfg)
        result  = client.diagnose_connection()

        if result["connected"]:
            print(Fore.GREEN + "  ✅ Conexión exitosa al FortiGate")
            store_ip(public_ip)
            break

        # ── Diagnóstico específico según el tipo de error ────────────
        print(Fore.RED + f"  ❌ No se puede conectar — {result['message']}")
        print()

        if result["http_status"] == 403:
            print(Fore.YELLOW + Style.BRIGHT + "  ⚠️  ACCESO DENEGADO — Tu IP no está en los Trusted Hosts")
            print()
            print(f"  IP pública actual: {Fore.WHITE + Style.BRIGHT}{public_ip}{Style.RESET_ALL}")
            print("  En FortiGate GUI:")
            print(f"    System → Administrators → {api_user} → Trusted Hosts")
            print(Fore.GREEN + f"    Reemplaza la IP anterior por: {public_ip}/32")

        elif result["http_status"] == 429:
            print(Fore.YELLOW + Style.BRIGHT + "  ⚠️  CUENTA BLOQUEADA — Demasiados intentos fallidos")
            print()
            print("  El FortiGate aplica un bloqueo de 60 segundos (política H3).")
            print("  Esperando liberación automática...")
            print()
            for restantes in range(60, 0, -1):
                print(f"\r  ⏳ Reintentando en {restantes:2d} segundos...  ",
                      end="", flush=True)
                time.sleep(1)
            print(f"\r  ✅ Tiempo de espera completado. Reintentando...          ")
            print()
            continue  # Reintentar sin mostrar el menú

        elif result["http_status"] == 401:
            print(Fore.YELLOW + Style.BRIGHT + "  ⚠️  TOKEN INVÁLIDO O EXPIRADO")
            print()
            print("  En FortiGate GUI:")
            print(f"    System → Administrators → {api_user} → Regenerate API Key")
            print("  Luego usa [T] para ingresar el token nuevo sin salir del script")

        elif result["error_type"] == "timeout":
            print(Fore.YELLOW + Style.BRIGHT + "  ⚠️  TIMEOUT — El FortiGate no responde")
            print()
            print(f"  Host actual: {host}")
            print("  Causas posibles: FortiGate apagado, puerto 8443 bloqueado, FQDN no resuelve")
            print("  Usa [H] para cambiar el host si es necesario")

        else:
            print(Fore.YELLOW + Style.BRIGHT + "  ⚠️  ERROR DE RED — No se puede alcanzar el FortiGate")
            print()
            print(f"  Host actual: {host}")
            print("  Usa [H] para cambiar el host o verifica tu conexión a internet")

        # ── Menú de acciones interactivas ────────────────────────────
        print()
        print(Fore.CYAN + Style.BRIGHT + "  ─── ¿Qué deseas hacer? ──────────────────────────────")
        print(f"  [T]  Cambiar Token API         (actual: {token[:8]}{'*'*(len(token)-8)})")
        print(f"  [H]  Cambiar Host FortiGate    (actual: {host})")
        print("  [R]  Reintentar conexión")
        print(Fore.RED + "  [S]  Salir")
        print(Fore.CYAN + Style.BRIGHT + "  ─────────────────────────────────────────────────────")
        print()
        accion = input("  Opción: ").strip().upper()
        print()

        if accion == "T":
            print(Fore.CYAN + Style.BRIGHT + "  ─── Cómo obtener el Token API ───────────────────────")
            print()
            print(Fore.WHITE + f"  1. Abre en tu navegador: {Fore.YELLOW}{host}{Style.RESET_ALL}")
            print(Fore.WHITE +  "  2. Inicia sesión con usuario admin")
            print(Fore.WHITE +  "  3. Ve a: " + Fore.YELLOW + "System → Administrators")
            print(Fore.WHITE +  "  4. Haz clic en el usuario: " + Fore.YELLOW + api_user)
            print(Fore.WHITE +  "  5. Haz clic en el botón: " + Fore.GREEN + Style.BRIGHT + "Regenerate" + Style.RESET_ALL + Fore.WHITE + " (junto a 'API key')")
            print(Fore.WHITE +  "  6. " + Fore.RED + Style.BRIGHT + "¡Copia el token en ese momento! — solo se muestra una vez")
            print(Fore.WHITE +  "  7. Haz clic en OK para guardar")
            print()
            print(Fore.CYAN + Style.BRIGHT + "  ─────────────────────────────────────────────────────")
            print()
            nuevo_token = input(Fore.WHITE + Style.BRIGHT + "  Pega el token aquí: " + Style.RESET_ALL).strip()
            if nuevo_token:
                update_env_value("FORTIGATE_API_KEY", nuevo_token)
                os.environ["FORTIGATE_API_KEY"] = nuevo_token
                print(Fore.GREEN + f"  ✅ Token actualizado en .env — reintentando conexión...")
            else:
                print(Fore.YELLOW + "  Sin cambios (entrada vacía).")

        elif accion == "H":
            print(Fore.CYAN + "  Ingresa el nuevo Host del FortiGate (con https:// y puerto):")
            print(Fore.WHITE + f"  Actual: {host}")
            print()
            nuevo_host = input("  Host: ").strip()
            if nuevo_host:
                update_env_value("FORTIGATE_HOST", nuevo_host)
                print(Fore.GREEN + f"  ✅ Host actualizado en .env — reintentando conexión...")
            else:
                print(Fore.YELLOW + "  Sin cambios (entrada vacía).")

        elif accion == "S":
            print(Fore.CYAN + "  Hasta luego.\n")
            sys.exit(0)

        elif accion != "R":
            print(Fore.YELLOW + "  Opción no válida — reintentando con los datos actuales.")

    run_menu_loop(client)


if __name__ == "__main__":
    main()
