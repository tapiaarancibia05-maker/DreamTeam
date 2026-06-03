# Parte III — Arquitectura del software e integración

Describe **cómo se integran** los componentes: capas de software, flujos de datos, bases de datos y conexiones de red (FortiGate, AWS, switch Cisco, panel web).

---

## 3.1 Vista de arquitectura física y lógica

```mermaid
flowchart TB
  subgraph Usuarios
    OP[Operador navegador]
    WIFI[Usuario red LAN / cautivo]
  end

  subgraph AWS["AWS us-east-1 (cuenta estudiante)"]
    FE[Frontend Next.js\n32.192.129.186:3000]
    BE[Backend FastAPI + FreeRADIUS\n34.231.132.86]
    SYS[Syslog + ingesta\n32.192.27.94]
    RDS[(RDS MySQL\nlogs_seguridad)]
  end

  subgraph Lab["Laboratorio on-prem"]
    FG[FortiGate FGT-50E\nfortidream.fortiddns.com]
    SW[Cisco Catalyst 2960\npuerto lan5]
    PC[PCs clientes]
  end

  OP -->|HTTPS HTTP| FE
  FE -->|JWT REST /api/*| BE
  BE -->|API v2 HTTPS| FG
  BE -->|3306| RDS
  BE -->|1812 UDP| FG
  SYS -->|3306| RDS
  FG -->|syslog 514 UDP| SYS
  FG ---|lan5| SW
  SW --- PC
  WIFI -->|cautivo + RADIUS| FG
  FG -->|RADIUS| BE
```

---

## 3.2 Arquitectura de software (capas)

```text
┌─────────────────────────────────────────────────────────┐
│  Capa presentación — Next.js (FortiLink-Dash-Frontend)   │
│  Login, FortiGate, Analytics, SOC, Configuración usuarios │
└───────────────────────────┬─────────────────────────────┘
                            │ HTTP + Bearer JWT
┌───────────────────────────▼─────────────────────────────┐
│  Capa aplicación — FastAPI (FortiLink-Dash-Backend)      │
│  Routers: auth, fortigate, users, analytics, dashboard_  │
│  users, soc                                              │
└───────┬─────────────────────────────┬───────────────────┘
        │                             │
        ▼                             ▼
┌───────────────┐             ┌───────────────────┐
│ FortiGate API │             │ RDS logs_seguridad │
│ (REST v2)     │             │ PyMySQL            │
└───────────────┘             └───────────────────┘
```

### Módulos backend relevantes

| Módulo / router | Responsabilidad |
|-----------------|-----------------|
| `app/auth.py` | Login JWT, permisos efectivos |
| `app/routers/fortigate.py` | Interfaces, clientes LAN, health |
| `app/routers/users.py` | CRUD `users` (cautivo) |
| `app/routers/dashboard_users.py` | CRUD `dashboard_users` |
| `app/routers/analytics.py` | Agregaciones sobre `traffic_sessions` |
| `app/routers/soc.py` | Compliance y bloqueos (Forti API) |
| `app/soc/fortigate_baseline_core.py` | Reglas baseline SOC |
| `app/fortigate_syslog_parser.py` | Parseo líneas traffic → SQL |

---

## 3.3 Integración por flujo

### 3.3.1 Panel web (operador)

1. El navegador carga el frontend (Next.js).
2. `POST /api/auth/login` valida `dashboard_users` en RDS.
3. El cliente guarda el JWT y llama `GET /api/auth/me`.
4. Cada pantalla usa `RouteGuard` según permisos (`permissions.py`).
5. Las peticiones van a `NEXT_PUBLIC_API_URL` (backend AWS), no al Forti directamente.

### 3.3.2 Monitoreo FortiGate (interfaces / clientes)

1. Frontend → `GET /api/fortigate/interfaces`.
2. Backend consulta Forti API: CMDB + monitor (DHCP, device-monitor).
3. Consolida clientes por interfaz (evita duplicados entre LANs).
4. No persiste clientes en RDS en tiempo real; es lectura en vivo del Forti.

### 3.3.3 Portal cautivo (usuario de red)

1. PC se conecta a `lan`…`lan5` del Forti.
2. Forti redirige al portal cautivo y envía credenciales a **RADIUS** (backend AWS).
3. FreeRADIUS consulta vista **`radcheck`** → tabla **`users`** en RDS.
4. `Access-Accept` → tráfico forward con campo `user` en syslog.

### 3.3.4 Analytics

1. Forti envía syslog UDP al servidor **32.192.27.94**.
2. `rsyslog` escribe `/var/log/fortigate/fortigate.log`.
3. Timer ejecuta `ingest_fortigate_syslog.py` cada minuto.
4. Inserts en **`traffic_sessions`**; cursor en **`ingest_cursor`**.
5. Frontend consume `/api/analytics/*` (solo lectura agregada).

### 3.3.5 SOC (bloqueos y compliance)

1. Frontend → `/api/soc/baseline/compliance` o `/api/soc/blocks/*`.
2. Backend usa token API usuario **Dream** hacia FortiGate.
3. Crea/modifica address, grupos, políticas en el Forti (grupo `SOC_BLOCKLIST`).
4. **No** requiere tablas nuevas en RDS para operar.

### 3.3.6 Red física lan5 + switch Cisco

```text
Forti puerto lan5 (192.168.50.99/24)
        │
        └── Catalyst 2960 (IOS 12.2) ── PCs / dispositivos
```

El panel muestra el switch como cliente `Switch` vía **device-monitor** del Forti.  
La administración del switch (VLANs, puertos) por SSH/Ansible es **pendiente** (`automation/`); no está integrada al dashboard aún.

---

## 3.4 Modelo de datos (integración lógica)

```mermaid
erDiagram
  dashboard_users ||..o{ panel_login : "JWT"
  users ||--o{ radcheck : "vista RADIUS"
  users ||..o{ traffic_sessions : "user_name = Username"
  traffic_sessions }o--|| ingest_cursor : "ingesta syslog"
  fortigate_api ||..o{ traffic_sessions : "logs forward"
```

| Almacén | Contenido | Integración |
|---------|-----------|-------------|
| `dashboard_users` | Operadores del panel | Desacoplado de `users` |
| `users` | Cautivo Wi‑Fi/LAN | RADIUS + opcional correlación analytics |
| `traffic_sessions` | Eventos de tráfico | Syslog Forti → script |
| FortiGate config | Políticas, interfaces, bloqueos SOC | API REST |

---

## 3.5 Seguridad en la arquitectura

| Frontera | Mecanismo |
|----------|-----------|
| Panel ↔ Backend | JWT 12 h, HTTPS recomendado en producción |
| Backend ↔ RDS | SG restringido, credenciales en `.env.local` |
| Backend ↔ Forti | API token usuario Dream, trusthost por IP AWS |
| Forti ↔ RADIUS | Secreto compartido FreeRADIUS |
| RDS passwords cautivo | Cleartext en `users` (requisito RADIUS; UI enmascarada) |

---

## 3.6 Despliegue y configuración (integración operativa)

| Archivo / variable | Efecto en arquitectura |
|------------------|------------------------|
| Backend `.env.local` | `DB_*`, `FORTIGATE_*`, `JWT_SECRET`, `SOC_*`, CORS |
| Frontend build | `NEXT_PUBLIC_API_URL=http://34.231.132.86:8000` |
| Syslog `.env` | Mismas `DB_*` para ingesta |
| Forti CMDB | RADIUS server, syslog profile, políticas cautivas lan1–lan5 |

---

## 3.7 Funciones y endpoints expuestos (mapa rápido)

| Área | API base | Persistencia |
|------|----------|--------------|
| Auth | `/api/auth/*` | RDS `dashboard_users` |
| FortiGate UI | `/api/fortigate/*` | Forti (tiempo real) |
| Usuarios red | `/api/users` | RDS `users` |
| Analytics | `/api/analytics/*` | RDS `traffic_sessions` |
| SOC | `/api/soc/*` | Forti CMDB |

OpenAPI completo: `http://34.231.132.86:8000/docs` (con backend en marcha).

---

## 3.8 Evolución arquitectónica prevista

| Mejora | Impacto arquitectónico |
|--------|------------------------|
| Carpeta `automation/` | Ansible/pyATS hacia Cisco lan5; informe Evaluación 3 |
| Agente local o VPN | Gestión switch desde panel sin exponer SSH a Internet |
| CI/CD | Pipeline Git → deploy automático EC2 |
| `is_active` usuarios red | Filtro en `radcheck`/RADIUS |

Seguimiento: [`PENDIENTES.md`](../../PENDIENTES.md).

---

## 3.9 Cómo leer esta documentación en evaluación

1. **Parte I** — Qué es el producto y cómo se gobierna (Git, bitácora, despliegue).
2. **Parte II** — Con qué se construyó (AWS, Forti, RDS, librerías).
3. **Parte III (este documento)** — Cómo se conecta todo en tiempo de ejecución.

Los manuales de usuario y programador profundizan operación diaria y detalle SQL/API respectivamente.

---

*Parte III — arquitectura e integración. Índice: [README](./README.md).*
