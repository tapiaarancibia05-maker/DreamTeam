# FortiLink Dash - Backend

API REST en FastAPI que integra con FortiGate (API v2) y expone endpoints consumidos por el frontend de FortiLink Dash.

## Requisitos

- Python 3.11+
- Acceso de red al FortiGate (host y puerto 443)
- API key o usuario/contraseña con permisos de lectura/operación

## Instalación local

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
source .venv/bin/activate       # Linux/Mac
pip install -r requirements.txt
copy .env.example .env.local    # Windows
cp .env.example .env.local      # Linux/Mac
```

Edite `.env.local` con host, token y CORS.

## Ejecución

```bash
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

## Endpoints principales

- `GET /api/fortigate/health`
- `GET /api/fortigate/status`
- `GET /api/fortigate/interfaces`
- `GET /api/fortigate/config`
- `PUT /api/fortigate/interfaces/{name}`
- `POST /api/fortigate/actions/reboot`
- `POST /api/fortigate/actions/save-config`
- `POST /api/fortigate/actions/shutdown`
- `GET /api/fortigate/actions/diagnostics`
- `GET /api/cisco/health`, `/api/cisco/interfaces` (campo `lanClients`)
- `GET /api/soc/baseline/compliance`, `/api/soc/blocks/*`

`GET /api/fortigate/interfaces` incluye `directLanClients` (dedup lan5 cuando Cisco responde).

Alertas §9: `GET /api/soc/alerts`, `POST /api/soc/alerts/evaluate`, `migrate_security_alerts.py`, `evaluate_security_alerts.py`.

Módulos Cisco: `cisco_forti_jump.py`, `cisco_client.py`, `cisco_identity.py`. Transporte AWS: `CISCO_TRANSPORT=forti_ssh`.

Documentación interactiva en `/docs` (Swagger UI). Runbook: `docs/CISCO_AWS_FORTI_JUMP.md`.

## Despliegue en servidor

1. Clonar este repo en el servidor.
2. Crear `.env.local` con los valores de producción.
3. Ajustar `CORS_ALLOWED_ORIGINS` con el dominio público del frontend.
4. Servir con `uvicorn` detrás de un reverse proxy (nginx/traefik) o usar `gunicorn` con workers.

```bash
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```
