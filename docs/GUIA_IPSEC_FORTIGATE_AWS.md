# Guía IPsec Site-to-Site — FortiGate ↔ AWS VPC

**Proyecto:** FortiLink Dash  
**Estado:** **Fuera de alcance en esta fase del proyecto** (referencia futura)  
**Motivo auditoría:** Criterio 2.5 — túnel IPsec del caso de estudio.

## Decisión del equipo (vigente)

**No se implementará VPN/IPsec en esta entrega** por las siguientes restricciones reales del laboratorio:

| Restricción | Impacto |
|------------|---------|
| Sin IP pública estable en el FortiGate / enlace apto para túnel site-to-site | AWS Customer Gateway y phase1 remoto requieren IP alcanzable y fija |
| Sin licencia FortiGate que habilite VPN IPsec en el modelo desplegado | El menú VPN / túneles IKE puede no estar disponible o limitado en firmware sin licencia |

**Alternativa adoptada (operativa hoy):**

- Integración **FortiGate REST API** (HTTPS) desde backend EC2.
- **Syslog** (UDP legado + TLS 6514) hacia EC2 syslog → RDS.
- **FreeRADIUS** en backend → RDS `users` para portal cautivo.
- Tráfico de gestión y datos del dashboard por red pública/VPC según diseño actual.

Esta guía se conserva como **documentación de referencia** si en el futuro el entorno dispone de IP pública y licenciamiento VPN.

---

## 1. Objetivo

Cifrar el tráfico entre la red local del FortiGate (`192.168.1.0/24` y LANs `lan/lan2/lan3`) y la VPC AWS (`10.0.100.0/24`), complementando la integración actual por API HTTPS y syslog.

## 2. Arquitectura propuesta

```text
[FortiGate Forti_Dream] <--IPsec IKEv2--> [AWS VPN Gateway] --> [VPC 10.0.100.0/24]
       |                                              |
  192.168.1.101                                 EC2 backend 10.0.100.120
                                                EC2 frontend 10.0.100.243
                                                EC2 syslog 10.0.100.4
```

## 3. Lado AWS (consola o CLI)

### 3.1 Customer Gateway

| Parámetro | Valor sugerido |
|-----------|----------------|
| IP pública FortiGate | `186.78.98.200` (WAN actual) |
| BGP ASN | `65000` (si usa BGP; opcional en estático) |
| Tipo | `ipsec.1` |

```bash
aws ec2 create-customer-gateway \
  --type ipsec.1 \
  --public-ip 186.78.98.200 \
  --bgp-asn 65000 \
  --tag-specifications 'ResourceType=customer-gateway,Tags=[{Key=Name,Value=FortiGate-Forti_Dream}]'
```

### 3.2 Virtual Private Gateway

Asociar a la VPC del proyecto (donde están las EC2 `10.0.100.x`).

```bash
aws ec2 create-vpn-gateway --type ipsec.1 \
  --tag-specifications 'ResourceType=vpn-gateway,Tags=[{Key=Name,Value=FortiLink-VPG}]'
aws ec2 attach-vpn-gateway --vpn-gateway-id vgw-XXXX --vpc-id vpc-XXXX
```

### 3.3 VPN Connection

- Tipo: **Static** (si no usa BGP).
- Rutas estáticas hacia redes LAN Forti: `192.168.1.0/24`, `192.168.50.0/24`, etc.
- Descargar configuración **Fortinet** desde la consola (incluye PSK y endpoints).

### 3.4 Route tables

En subnets privadas/públicas de EC2, propagar rutas hacia el VGW para redes remotas Forti.

## 4. Lado FortiGate (CLI)

Sustituir valores según archivo descargado de AWS (`VPN Gateway IP`, `Pre-Shared Key`, `Tunnel Inside CIDR`).

```text
config vpn ipsec phase1-interface
    edit "AWS-VPN-1"
        set interface "wan1"
        set ike-version 2
        set peertype any
        set net-device disable
        set proposal aes256-sha256
        set dhgrp 14
        set remote-gw <AWS_TUNNEL_OUTSIDE_IP>
        set psksecret <PRE_SHARED_KEY>
    next
end

config vpn ipsec phase2-interface
    edit "AWS-VPN-1"
        set phase1name "AWS-VPN-1"
        set proposal aes256-sha256
        set dhgrp 14
        set auto-negotiate enable
    next
end

config firewall address
    edit "AWS_VPC"
        set subnet 10.0.100.0 255.255.255.0
    next
end

config firewall policy
    edit 0
        set name "VPC-to-AWS"
        set srcintf "lan" "lan2" "lan3"
        set dstintf "AWS-VPN-1"
        set srcaddr "all"
        set dstaddr "AWS_VPC"
        set action accept
        set schedule "always"
        set service "ALL"
    next
end
```

## 5. Validación

| Prueba | Comando / acción |
|--------|------------------|
| Túnel UP | FortiGate GUI → VPN → IPsec Tunnels = **Up** |
| Ping RDS desde LAN | Desde PC en lan2: no aplica directo a RDS; validar ping a `10.0.100.120` |
| Desde EC2 a Forti LAN | `ping 192.168.1.101` desde backend |
| Tráfico cifrado | `diagnose sniffer packet AWS-VPN-1 'icmp' 4` en Forti |

## 6. Relación con FortiLink Dash

| Tramo | Sin IPsec (actual) | Con IPsec |
|-------|-------------------|-----------|
| API FortiGate | Internet HTTPS :443 | Puede usar IP privada si se enruta |
| Syslog | Internet UDP/TLS a 52.4.87.6 | Puede usar IP privada syslog |
| RADIUS | Internet a backend público | Preferir IP privada backend |

**Nota:** Tras IPsec, actualizar `FORTIGATE_HOST` / syslog solo si se mueven destinos a IP privada.

## 7. Evidencia para evaluación

- Captura túnel **Up** en FortiGate.
- Captura VPN Connection **Available** en AWS.
- Diagrama actualizado en informe (red híbrida con IPsec).
- Entrada en `BITACORA.md` con IDs de recursos AWS creados.

---

*Este documento cumple el requisito de documentación IPsec de la auditoría; la creación de recursos AWS debe realizarla el equipo con credenciales IAM.*
