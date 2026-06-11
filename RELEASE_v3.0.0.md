# FortiLink Dash — Release v3.0.0 (AWS)

**Rama:** `lab-v2`  
**Fecha referencia:** 2026-06-03  
**Entorno:** cuenta AWS estudiante `217722172106`, región `us-east-1`

## Alcance

- Dashboard Next.js + API FastAPI en EC2.
- RDS MySQL (`logs_seguridad`): usuarios cautivo, analytics, `dashboard_users`, `blocked_devices`.
- FortiGate on-prem vía DDNS + API Dream.
- Módulos: FortiGate panel, Analytics (syslog→RDS), SOC (baseline + bloqueos IP/URL/MAC), RBAC JWT.
- Portal cautivo RADIUS en backend AWS (`FL_RADIUS_CP`, lan–lan5 verificados por API).
- Automatización Eval 3: `automation/ansible`, `automation/pyats` (Cisco 2960 lan5).
- Panel Cisco + Data Center en frontend AWS; salto Forti SSH → Telnet switch (2026-06-11).
- `directLanClients` en FortiGate (deduplicación lan5 vs PCs del 2960).
- **Sprint 7 (post-release):** alertas §9 (V2/V5), `/dashboard/soc/alerts`, popup + sirena sincronizados (`SecurityAlertWatchdog`, `emergency-sound.ts` bucle muteado; validado AWS). **Silenciar** solo corta audio. Evolutivo: tono personalizado.

## URLs operativas

| Servicio | URL |
|----------|-----|
| Frontend | http://32.192.129.186:3000 |
| API | http://34.231.132.86:8000 |
| SOC compliance | http://32.192.129.186:3000/dashboard/soc/compliance |
| Cisco lan5 | http://32.192.129.186:3000/dashboard/cisco |
| Data Center | http://32.192.129.186:3000/dashboard/datacenter |
| SOC alertas | http://32.192.129.186:3000/dashboard/soc/alerts |

## Tag Git (opcional)

Cuando el equipo apruebe el corte:

```bash
git checkout lab-v2
git pull
git tag -a v3.0.0 -m "FortiLink Dash AWS v3: RBAC, SOC, analytics, cautivo, bloqueos"
git push origin v3.0.0
```

## Validación rápida

```powershell
$env:FORTILINK_API_BASE="http://34.231.132.86:8000"
$env:SOC_SMOKE_USER="admin"
$env:SOC_SMOKE_PASSWORD="<password>"
python FortiLink-Dash-Backend/scripts/run_aws_smoke.py
```

## Documentación

- Operación: `AWS_V3_OPERACION.md`
- Pendientes: `PENDIENTES.md`
- Informe: `docs/documentacion-tecnica/`
- Eval 3: `docs/EVALUACION3_AUTOMATION.md`

## Lab histórico

- VMs `192.168.1.109`–`112`: ver `LAB_V2.md` (no destino de despliegue actual).
