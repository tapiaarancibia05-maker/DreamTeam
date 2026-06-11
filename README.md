# FortiLink Dash

Plataforma de monitoreo y gestión de FortiGate compuesta por dos proyectos independientes, pensados para desplegarse en **dos servidores distintos**.

> **Operación actual:** solo **AWS v3** (nube). Cambios de producto → despliegue en EC2/RDS AWS; no usar lab VMs ni runtime local. Guía: [`AWS_V3_OPERACION.md`](AWS_V3_OPERACION.md).

## Documentación técnica (informe del proyecto)

Carpeta académica en GitHub (tres partes, como “plano” del software):

- [`docs/documentacion-tecnica/README.md`](docs/documentacion-tecnica/README.md) — índice
- Parte I: descripción, ciclo de vida y control de cambios
- Parte II: entorno, herramientas, servicios e infraestructura
- Parte III: arquitectura e integración (FortiGate, AWS, RDS, Cisco lan5)

Manuales operativos: [`MANUAL_USUARIO_FORTILINK_DASH.md`](MANUAL_USUARIO_FORTILINK_DASH.md) (v1.4) · [`MANUAL_PROGRAMADOR_BD_FORTILINK_DASH.md`](MANUAL_PROGRAMADOR_BD_FORTILINK_DASH.md) (v1.3)

Guías lab/AWS: [`docs/CISCO_AWS_FORTI_JUMP.md`](docs/CISCO_AWS_FORTI_JUMP.md) · [`docs/FORTI_ADMIN_RECOVERY.md`](docs/FORTI_ADMIN_RECOVERY.md) · [`docs/CISCO_2960_LAN5_SETUP.md`](docs/CISCO_2960_LAN5_SETUP.md)

## Estructura

```
FortiLink Dash/
├── FortiLink-Dash-Backend/      # API FastAPI (Python) que integra con FortiGate
├── FortiLink-Dash-Frontend/     # Panel web Next.js (TypeScript)
├── automation/                  # Ansible + pyATS (Cisco 2960 lan5, Eval 3)
├── docs/                        # Informe técnico, navegación RBAC, Eval 3
├── deploy/                      # Scripts lab y AWS v3
├── AWS_V3_OPERACION.md          # Entorno activo (solo nube)
├── RELEASE_v3.0.0.md            # Notas de release
└── README.md                    # Este archivo
```

Cada subproyecto tiene su propio `README.md`, `package.json`/`requirements.txt`, `.env.example`, `Dockerfile` y `.gitignore`.

## Arquitectura

```
[ Navegador ]
     │
     ▼
[ Frontend Next.js ]  ──(NEXT_PUBLIC_API_URL)──►  [ Backend FastAPI ] ──► [ FortiGate API ]
                              │
                              └── SSH jump ──► [ Cisco 2960 lan5 ]
```

- El frontend usa `NEXT_PUBLIC_API_URL` hacia el backend (FortiGate, Cisco, SOC, analytics).
- El backend valida CORS usando `CORS_ALLOWED_ORIGINS`.
- Las credenciales del FortiGate viven únicamente en el backend.

## Desarrollo local (sin Docker)

### 1. Backend

```bash
cd FortiLink-Dash-Backend
python -m venv .venv
.venv\Scripts\activate          # Windows
source .venv/bin/activate       # Linux/Mac
pip install -r requirements.txt
copy .env.example .env.local    # Windows
cp .env.example .env.local      # Linux/Mac
# Editar .env.local con host/API key del FortiGate
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Swagger UI: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

### 2. Frontend

En otra terminal:

```bash
cd FortiLink-Dash-Frontend
copy .env.example .env.local    # Windows
cp .env.example .env.local      # Linux/Mac
# Editar .env.local si usas otro puerto/host para el backend
npm install
npm run dev
```

UI: [http://localhost:9002](http://localhost:9002)

## Desarrollo local (con Docker Compose)

Requiere Docker Desktop.

```bash
# Preparar variables de entorno del backend
cd FortiLink-Dash-Backend
copy .env.example .env.local
# Editar .env.local con los datos del FortiGate
cd ..

# Levantar ambos servicios
docker compose up --build
```

- Frontend: [http://localhost:9002](http://localhost:9002)
- Backend: [http://localhost:8000/docs](http://localhost:8000/docs)

Para detener: `docker compose down`

## Despliegue en dos servidores

### Servidor A — Backend

1. Subir solo la carpeta `FortiLink-Dash-Backend/` (o su repo Git).
2. Crear `.env.local` con:
   - `FORTIGATE_HOST`, `FORTIGATE_API_KEY`, `FORTIGATE_VDOM`, etc.
   - `CORS_ALLOWED_ORIGINS=https://panel.midominio.com` (dominio público del frontend).
3. Construir y correr:

   ```bash
   docker build -t fortilink-backend .
   docker run -d --name fortilink-backend \
     --env-file .env.local \
     -p 8000:8000 --restart unless-stopped \
     fortilink-backend
   ```

4. Exponer vía reverse proxy (nginx/traefik) en HTTPS, por ejemplo `https://api.midominio.com`.

### Servidor B — Frontend

1. Subir solo la carpeta `FortiLink-Dash-Frontend/` (o su repo Git).
2. Crear `.env.local` (o `.env.production`) con:

   ```env
   NEXT_PUBLIC_API_URL=https://api.midominio.com
   ```

3. Construir y correr:

   ```bash
   docker build \
     --build-arg NEXT_PUBLIC_API_URL=https://api.midominio.com \
     -t fortilink-frontend .
   docker run -d --name fortilink-frontend \
     -p 9002:9002 --restart unless-stopped \
     fortilink-frontend
   ```

4. Exponer detrás de reverse proxy en HTTPS, por ejemplo `https://panel.midominio.com`.

### Checklist de red entre servidores

- Servidor A (backend) debe alcanzar el FortiGate por HTTPS (puerto 443).
- Servidor B (frontend) debe poder hacer HTTPS hacia Servidor A.
- `CORS_ALLOWED_ORIGINS` del backend debe incluir el dominio público del frontend.
- `NEXT_PUBLIC_API_URL` del frontend debe apuntar al dominio público del backend.

## Variables de entorno clave

| Proyecto | Variable | Propósito |
|----------|----------|-----------|
| Backend  | `FORTIGATE_HOST` | IP/hostname del FortiGate |
| Backend  | `FORTIGATE_API_KEY` | Token de API del FortiGate |
| Backend  | `FORTIGATE_VDOM` | VDOM (usualmente `root`) |
| Backend  | `FORTIGATE_VERIFY_SSL` | `true`/`false` verificar certificado |
| Backend  | `FORTIGATE_TOKEN_IN_QUERY` | `true`/`false` enviar token como query |
| Backend  | `CORS_ALLOWED_ORIGINS` | Orígenes permitidos (coma-separados) |
| Frontend | `NEXT_PUBLIC_API_URL` | URL pública del backend |

## Endpoints principales (backend)

- `GET /api/fortigate/health`
- `GET /api/fortigate/status`
- `GET /api/fortigate/interfaces`
- `GET /api/fortigate/config`
- `PUT /api/fortigate/interfaces/{name}`
- `POST /api/fortigate/actions/reboot`
- `POST /api/fortigate/actions/save-config`
- `POST /api/fortigate/actions/shutdown`
- `GET /api/fortigate/actions/diagnostics`
- `GET /api/cisco/interfaces` — puertos + `lanClients`
- `GET /api/cisco/health` — transporte y salto Forti
- `GET /api/soc/baseline/compliance` — cumplimiento SOC
- `GET /api/soc/alerts` — alertas violación seguridad
- `POST /api/soc/alerts/evaluate` — evaluar reglas V2/V5

**Producción AWS v3 (2026-06-11):** panel Cisco, clientes LAN, **alertas §9** con popup + sirena sincronizados 24/7 (Silenciar solo audio) en http://32.192.129.186:3000
