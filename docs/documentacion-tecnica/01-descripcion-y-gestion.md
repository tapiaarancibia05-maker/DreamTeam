# Parte I — Descripción del software y gestión del proyecto

**Proyecto:** FortiLink Dash  
**Carrera:** Ingeniería en Conectividad y Redes — Duoc UC  
**Asignatura:** Redes / SDN (entrega según calendario del curso)

---

## 1.1 Nombre y propósito

**FortiLink Dash** es una plataforma web de **monitoreo, gestión y seguridad operativa** orientada a un FortiGate de laboratorio (modelo **FGT-50E**, firmware 6.2.x). Centraliza en un solo panel tareas que antes exigían entrar a la consola del firewall o a varios servicios por separado.

| Objetivo | Descripción |
|----------|-------------|
| Visibilidad | Estado de interfaces LAN, clientes conectados y capacidad de enlace |
| Operación | Activar/desactivar interfaces autorizadas desde el navegador |
| Analítica | Gráficos de tráfico a partir de syslog del FortiGate |
| Seguridad (SOC) | Cumplimiento de baseline y bloqueo de IP/URL |
| Identidad | Gestión de usuarios del panel y usuarios del portal cautivo (RADIUS) |

El software **no reemplaza** al FortiGate: lo **complementa** mediante su API REST y servicios de red (RADIUS, syslog).

---

## 1.2 Público al que va dirigido

| Perfil | Uso |
|--------|-----|
| **Administrador del laboratorio** | Configuración completa, usuarios del panel, SOC, FortiGate |
| **Supervisor / operador** | Monitoreo, analytics, bloqueos SOC, usuarios de red |
| **Usuario de solo lectura** | Consulta de interfaces y clientes LAN |
| **Usuario final de la red** | Portal cautivo del FortiGate (fuera del panel web; credenciales en tabla `users`) |

Manual operativo: [`MANUAL_USUARIO_FORTILINK_DASH.md`](../../MANUAL_USUARIO_FORTILINK_DASH.md).

---

## 1.3 Funcionalidades principales (resumen)

1. **Panel FortiGate** — Interfaces físicas/lógicas; **Detalle clientes LAN** (`directLanClients`, sin duplicar PCs del switch en lan5).
2. **Panel Cisco** — Puertos Catalyst 2960 en lan5; **Detalle clientes LAN** (`lanClients` en puertos conectados).
3. **Data Center** — Topología ISP → FortiGate → Cisco con enlaces a cada panel.
4. **Analytics** — Resumen, servicios, destinos, banda ancha, ranking de sitios por usuario.
5. **SOC** — Compliance de baseline Forti; bloqueo/desbloqueo IP, MAC y URL; **alertas de violación** (§9) con popup de emergencia y sirena para el operador.
6. **Usuarios de red** — CRUD e importación CSV para RADIUS/portal cautivo.
7. **Usuarios del dashboard** — Cuentas del panel con roles y permisos granulares (JWT).
8. **Autenticación** — Login seguro; sesión con permisos por ruta.

---

## 1.4 Ciclo de vida y mantenimiento del software

### Fases del ciclo de vida aplicadas

| Fase | Práctica en el proyecto |
|------|-------------------------|
| **Análisis** | Requerimientos de monitoreo Forti, cautivo, analytics y rúbrica académica |
| **Diseño** | Arquitectura separada frontend/backend; BD `logs_seguridad`; despliegue AWS |
| **Implementación** | Repositorio monorepo; ramas Git; despliegue en EC2 + RDS |
| **Pruebas** | Scripts `run_aws_smoke.py`, `run_aws_full_test.py`; validación manual en laboratorio |
| **Despliegue** | Scripts en `deploy/aws-backup/`; servicios `systemd` en Linux |
| **Operación** | Runbook [`AWS_V3_OPERACION.md`](../../AWS_V3_OPERACION.md); bitácora continua |
| **Mantenimiento** | Correcciones documentadas en `BITACORA.md`; pendientes en `PENDIENTES.md` |

### Mantenimiento correctivo y evolutivo

- **Correctivo:** errores de sesión, reporte de interfaz LAN, portal cautivo, conectividad RDS (registrados en bitácora).
- **Evolutivo:** módulo SOC, RBAC, UI analytics, panel Cisco desde AWS (jump Forti, 2026-06-11), **alertas §9 Sprint 7** (`security_alerts`, popup emergencia `SecurityAlertWatchdog`), Ansible/pyATS en `automation/` (Evaluación 3).
- **Preventivo:** respaldos locales `_respaldos/`, snapshots AWS en `deploy/aws-backup/`, tag Git en hitos (`backup-prod-*`, propuesta `v3.0.0`).

---

## 1.5 Control de cambios y flujo de trabajo

El control de versiones usa **Git** en GitHub (`DreamTeam`, rama principal de trabajo **`lab-v2`**).

```text
[ Desarrollo local o Cursor ]
        │
        ▼
  Commit en rama (lab-v2)
        │
        ▼
  git push origin lab-v2
        │
        ▼
  Despliegue manual a AWS (SSH + scripts deploy)
        │
        ▼
  Validación smoke / pruebas en laboratorio físico
        │
        ▼
  Registro en BITACORA.md + PROMPT_MAESTRO (espejo)
```

### Reglas del equipo

| Regla | Motivo |
|-------|--------|
| No commitear `.env.local`, llaves `.pem` ni `secrets.local.json` | Seguridad |
| Documentar cambios técnicos en **BITACORA** y **prompt maestro** | Trazabilidad para evaluación y continuidad |
| Cambios pequeños y verificables | Rollback sencillo en EC2 |
| Producción histórica (`34.192.x`) congelada; operar en **AWS v3** | Evitar mezclar entornos |

### Ramas y producción

- **Rama de integración:** `lab-v2` (código actual desplegado en AWS estudiante).
- **Rama `main`:** referencia histórica de producción antigua; no es el entorno activo del curso.
- **Despliegue a producción (AWS v3):** no es CI/CD automático; se ejecutan scripts PowerShell/Bash (`deploy-soc-aws.ps1`, `deploy-frontend-aws.ps1`) y reinicio de `systemd` en las EC2.

### Documentación como parte del cambio

Cualquier cambio de esquema BD, API o flujo operativo debe actualizar, cuando corresponda:

- `MANUAL_PROGRAMADOR_BD_FORTILINK_DASH.md`
- `MANUAL_USUARIO_FORTILINK_DASH.md` (si afecta la UI)
- Esta carpeta `docs/documentacion-tecnica/`
- `PENDIENTES.md` al cerrar tareas

---

## 1.6 Cómo se manipula y dirige el software (operación diaria)

| Actividad | Responsable típico | Herramienta |
|-----------|-------------------|-------------|
| Acceso al panel | Operador | Navegador → `http://32.192.129.186:3000` |
| Alta usuario cautivo | Admin/supervisor | Panel → Usuarios de red |
| Revisar tráfico | Admin/supervisor | Panel → Analytics |
| Bloquear amenaza | Admin/supervisor | Panel → SOC → Bloqueos |
| Cambio de código | Desarrollador | IDE + Git + deploy AWS |
| FortiGate (RADIUS, syslog, trusthost) | Admin red | Consola Forti + scripts Python en EC2 backend |
| Base de datos | Admin infra | RDS MySQL; respaldo con `mysqldump` |

Arranque del entorno cloud si está apagado: ver sección RDS/EC2 en [`AWS_V3_OPERACION.md`](../../AWS_V3_OPERACION.md).

---

## 1.7 Estructura del repositorio (visión general)

```text
FortiLink Dash/
├── FortiLink-Dash-Backend/     # API FastAPI
├── FortiLink-Dash-Frontend/    # UI Next.js
├── docs/
│   └── documentacion-tecnica/  # Este informe (Partes I–III)
├── deploy/aws-backup/          # Recreación y despliegue AWS
├── BITACORA.md
├── PENDIENTES.md
├── MANUAL_USUARIO_*.md
├── MANUAL_PROGRAMADOR_*.md
└── AWS_V3_OPERACION.md
```

---

*Parte I — lista para lectura en evaluación. Continuar con [Parte II](./02-entorno-servicios-e-infraestructura.md).*
