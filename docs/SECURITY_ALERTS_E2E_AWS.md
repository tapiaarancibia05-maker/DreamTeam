# Prueba E2E — Alertas §9 en AWS v3

**Entorno:** backend `34.231.132.86:8000`, frontend `32.192.129.186:3000`  
**Fecha referencia:** 2026-06-11

## Objetivo

Validar el flujo completo: evaluación de reglas → alerta en RDS → panel SOC → popup emergencia → acción del operador.

## Pre-requisitos

1. Tabla `security_alerts` migrada en RDS (`migrate_security_alerts.py` en EC2).
2. Usuario panel con `soc:view` y `soc:action` (p. ej. `admin`).
3. Timer opcional: `fortilink-security-alerts.timer` (cada 10 min).

## A. Prueba API automatizada (desde PC)

```powershell
$env:FORTILINK_API_BASE = "http://34.231.132.86:8000"
$env:SOC_SMOKE_USER = "admin"
$env:SOC_SMOKE_PASSWORD = "<password>"
cd FortiLink-Dash-Backend
python scripts/run_security_alerts_e2e.py
```

**PASS esperado:** login OK, `evaluate` 200, `summary` con contadores, listado `open` (0 o más).

Opcional reconocer primera alerta:

```powershell
python scripts/run_security_alerts_e2e.py --ack-first
```

## B. Forzar alerta V2 (si no hay tráfico suficiente)

En EC2 backend, bajar umbral temporalmente en `.env.local`:

```bash
ALERT_TRAFFIC_BYTES_THRESHOLD=1048576
ALERT_TRAFFIC_WINDOW_MINUTES=1440
```

Reiniciar backend y ejecutar:

```bash
cd ~/FortiLink-Dash-Backend
. .venv/bin/activate
python scripts/evaluate_security_alerts.py
```

Restaurar umbrales de producción tras la prueba (ver `.env.aws.example`).

## C. Prueba UI — popup emergencia

1. Cerrar sesión o usar ventana privada.
2. Iniciar sesión en http://32.192.129.186:3000
3. Dejar abierto cualquier `/dashboard/*` (no hace falta estar en Alertas).
4. Generar alerta **nueva** (botón **Evaluar reglas** en SOC → Alertas, o timer/job).
5. **Esperado:** popup rojo pantalla completa + sirena (si hay audio).
6. **Silenciar:** solo corta sirena; popup rojo permanece.
7. **Atender y bloquear:** corta sirena; abre diálogo de respuesta.

**Demo rápida en EC2:** `python3 scripts/seed_test_security_alert.py` (alerta `[PRUEBA E2E]`).
7. **Atender y bloquear:** segundo diálogo; bloqueo usuario (V2) vía SOC.

> El watchdog ignora alertas ya abiertas en el primer poll tras login (baseline). Para ver popup, la alerta debe crearse **después** de iniciar sesión.

## D. Evidencia para informe (§8)

| Captura | Qué mostrar |
|---------|-------------|
| 1 | Salida `run_security_alerts_e2e.py` PASS |
| 2 | Panel `/dashboard/soc/alerts` con al menos una fila |
| 3 | Popup emergencia (opcional si timing lo permite) |
| 4 | `systemctl list-timers fortilink-security-alerts.timer` en EC2 |

Guardar en `docs/evidencias/eval3/` (crear carpeta al exportar PDF).

## E. Timer systemd en EC2

```bash
bash ~/deploy/local/setup-security-alerts-timer.sh
# o tras deploy-soc-aws.ps1 (instalación automática)
systemctl status fortilink-security-alerts.timer
journalctl -u fortilink-security-alerts.service -n 20
```

## Rollback

```bash
sudo systemctl disable --now fortilink-security-alerts.timer
```
