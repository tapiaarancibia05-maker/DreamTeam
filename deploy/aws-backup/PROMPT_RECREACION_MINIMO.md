# Recreación MÍNIMA — FortiLink Dash (cuenta nueva / estudiante)

> Solo lo **indispensable** para que el proyecto siga funcionando: dashboard, API,
> analytics, portal cautivo (RADIUS), ingesta de syslog del FortiGate.
>
> **No** recrees NAT, VPN, 7 subnets ni toda la VPC de producción. Usa este documento
> en lugar de `PROMPT_RECREACION.md` si el objetivo es **operar el proyecto**, no clonar
> la red al detalle.

---

## Qué necesita el proyecto (4 piezas)

| # | Pieza | Para qué |
|---|--------|----------|
| 1 | **Base de datos** `logs_seguridad` | Usuarios, `traffic_sessions`, vista `radcheck` (RADIUS) |
| 2 | **Backend** | FastAPI `:8000`, API FortiGate, **FreeRADIUS** `:1812/udp` |
| 3 | **Frontend** | Next.js `:3000`, dashboard |
| 4 | **Syslog + ingesta** | Recibe logs del FortiGate `:514/udp` y carga sesiones en la BD |

FortiGate (on-prem, `fortidream.fortiddns.com`) debe apuntar a las **nuevas IPs públicas** de backend (RADIUS) y syslog.

---

## Arquitectura mínima recomendada

```
Internet ──► IGW
              │
   VPC 10.0.0.0/16
   └── Subnet PÚBLICA 10.0.100.0/24 (us-east-1a)
         ├── EC2 Backend   (API :8000 + FreeRADIUS :1812)
         ├── EC2 Frontend  (Next.js :3000)
         ├── EC2 Syslog    (rsyslog :514 + timer ingesta)
         └── RDS MySQL  O  MariaDB en la misma EC2 backend (más barato en créditos)
```

**Un solo Security Group** (tipo `SG-Bastion`) en las 3 EC2, con reglas mínimas:

| Inbound | Puerto | Origen |
|---------|--------|--------|
| SSH | 22 | Tu IP (no 0.0.0.0/0 si puedes) |
| HTTP API | 8000 | 0.0.0.0/0 |
| Next.js | 3000 | 0.0.0.0/0 |
| Syslog | 514 udp | IP pública del FortiGate |
| RADIUS | 1812 udp | IP pública del FortiGate |
| HTTPS (opc.) | 443 | 0.0.0.0/0 (si pones nginx en frontend) |

| Outbound | Nota |
|----------|------|
| Todo o al menos 443, 8443 hacia FortiGate, 3306 hacia RDS | Backend habla con Forti y BD |

**No crear:** NAT Gateway, VGW/IPsec, subnet `privada1`, 5 subnets RDS (salvo que uses RDS y el asistente pida 2 AZ).

---

## Opción de BD (elige una)

### A) RDS MySQL (más parecido a producción)
- `db.t3.micro`, MySQL 8.4, 20 GB, **sin** acceso público.
- DB subnet group con **2 subnets privadas** en 2 AZ (mínimo AWS).
- SG RDS: inbound **3306** solo desde el SG de las EC2.
- **Costo:** consume créditos de estudiante; apagar/eliminar cuando no uses el curso.

### B) MariaDB en la EC2 backend (más barato — como lab v2)
- Instalar MariaDB en la misma máquina del backend (`127.0.0.1` o IP privada).
- Restaurar el dump ahí.
- **Ahorras RDS**; suficiente para demo y desarrollo.

---

## EC2 (3 instancias)

| Rol | Tipo | SO | Servicios |
|-----|------|-----|-----------|
| Backend | t3.micro | Ubuntu 24.04 LTS | `fortilink-backend`, `freeradius`, `.env.local` |
| Frontend | t3.micro | Ubuntu 24.04 LTS | Next.js `:3000` |
| Syslog | t3.micro | Amazon Linux 2023 o Ubuntu | rsyslog, `fortilink-ingest.timer` |

- **Elastic IP** en cada una (o al menos backend y syslog) para que el FortiGate tenga IPs fijas.
- Key pair **nuevo** en la cuenta de estudiante.
- Mismo código del repo: `FortiLink-Dash-Backend`, `FortiLink-Dash-Frontend`.

Plantillas y scripts ya en el repo: `deploy/local/`, `FortiLink-Dash-Backend/deploy/`.

---

## Variables críticas (backend `.env.local`)

```env
FORTIGATE_HOST=fortidream.fortiddns.com:443
FORTIGATE_API_KEY=<tu API key>
DB_HOST=<endpoint RDS o 127.0.0.1 si MariaDB local>
DB_PORT=3306
DB_USER=admin
DB_PASSWORD=<clave>
DB_NAME=logs_seguridad
CORS_ALLOWED_ORIGINS=http://<IP_PUBLICA_FRONTEND>:3000
```

Frontend `.env.local`:

```env
NEXT_PUBLIC_API_URL=http://<IP_PUBLICA_BACKEND>:8000
```

Syslog ingesta: `DB_HOST` apuntando a la misma BD (RDS endpoint o IP privada del backend).

---

## Restaurar datos

1. Usar el **dump** de `logs_seguridad` que ya tienes (lab / respaldo RDS).
2. Importar desde backend o syslog: `mysql ... logs_seguridad < dump.sql`
3. Verificar: `users`, `traffic_sessions`, vista `radcheck`.

---

## FortiGate (obligatorio tras recrear)

Actualizar en el FortiGate (no en AWS):

| Parámetro | Valor nuevo |
|-----------|-------------|
| Syslog server | `<IP_PUBLICA_SYSLOG>:514` UDP |
| RADIUS server | `<IP_PUBLICA_BACKEND>:1812` |
| Secreto RADIUS | el mismo que configuraste en FreeRADIUS |
| Portal cautivo redirect | `http://<IP_PUBLICA_BACKEND>:8000/conexion-exitosa` (o https si lo montas) |
| Trusthost API (si aplica) | IP pública del **backend** |

Scripts en el repo (ejecutar **desde** la EC2 backend con `.env.local`):

```bash
export FORTILINK_SYSLOG_SERVER=<IP_SYSLOG>
python scripts/configure_fortigate_syslog_udp.py
python scripts/configure_fortigate_radius_lab.py   # ajustar env para IP/secreto prod
```

---

## Checklist “el proyecto funciona”

- [ ] `GET http://<backend>:8000/api/users` → lista usuarios
- [ ] `GET http://<backend>:8000/api/analytics/summary` → OK
- [ ] `GET http://<backend>:8000/api/fortigate/health` → `reachable: true`
- [ ] `http://<frontend>:3000/dashboard` → HTTP 200
- [ ] `radtest usuario@duocuc clave 127.0.0.1 0 <secreto>` → **Access-Accept**
- [ ] Tráfico en FortiGate → aparece en `traffic_sessions` tras la ingesta
- [ ] Login portal cautivo con usuario de `users`

---

## Qué NO hace falta recrear

| Omitir | Motivo |
|--------|--------|
| NAT Gateway | Las EC2 pueden vivir en subnet pública con IGW |
| VPN / VGW | En prod estaba caído; Forti se alcanza por Internet |
| 7 subnets y 3 route tables | Basta 1 subnet pública + (2 privadas solo si RDS) |
| SG `launch-wizard-*`, `SG-Syslog` sueltos | Un SG unificado basta |
| Múltiples Elastic IP “de más” | Solo las 3 EC2 activas |
| Clon exacto de reglas `ALL 0.0.0.0/0` | Endurecer seguridad |

---

## Orden sugerido de despliegue (cuenta estudiante)

1. VPC + subnet pública + IGW + route table `0.0.0.0/0 → IGW`
2. Security Group mínimo (tabla arriba)
3. Key pair + 3 EC2 + Elastic IPs
4. BD (RDS o MariaDB en backend) + **restore dump**
5. Desplegar backend → frontend → syslog (scripts `deploy/local/` adaptados)
6. Probar API y dashboard desde tu PC
7. Actualizar FortiGate (syslog, RADIUS, redirect)
8. Prueba portal cautivo + ingesta

---

## Referencia completa (solo si la necesitas)

- Detalle total de la cuenta vieja: `PROMPT_RECREACION.md` + `snapshot/us-east-1/*.json`
- Lab local equivalente: `LAB_V2.md` (VMs `.109`–`.112`)
