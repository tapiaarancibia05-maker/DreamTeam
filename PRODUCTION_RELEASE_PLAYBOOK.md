# FortiLink Dash - Production Release Playbook

This playbook defines the minimum safe flow to promote changes from test to production.

## 1) Release Preconditions

- Backend and frontend tests in test environment are green.
- Connectivity path is validated:
  - Frontend -> Backend
  - Backend -> FortiGate API
- Secrets are NOT stored in git (`.env.local`, API keys, passwords).
- A rollback point exists (last stable commit SHA and service status confirmed).

## 2) Branch and Tag Strategy

- Work on feature branches.
- Merge only validated changes into `main`.
- Create a release tag from `main`:

```bash
git checkout main
git pull
git tag -a vX.Y.Z -m "Release vX.Y.Z"
git push origin main --tags
```

Use the tag SHA as the deployment source on both servers.

## 3) Backend Production Deployment

Target server example: `192.168.1.110`

### 3.1 Update code

```bash
cd /home/miguel/FortiLink-Dash-Backend
git fetch --all --tags
git checkout vX.Y.Z
```

### 3.2 Validate environment

Ensure `.env.local` exists and includes at least:

- `FORTIGATE_HOST`
- `FORTIGATE_API_KEY`
- `FORTIGATE_VDOM`
- `CORS_ALLOWED_ORIGINS` (must include frontend production URL)

### 3.3 Install/update dependencies

```bash
cd /home/miguel/FortiLink-Dash-Backend
python3 -m venv .venv
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -r requirements.txt
```

### 3.4 Restart and verify service

```bash
sudo systemctl restart fortilink-backend
sudo systemctl status fortilink-backend --no-pager
curl http://127.0.0.1:8000/api/fortigate/health
```

Expected: HTTP 200 and `reachable=true` when Forti connectivity is healthy.

## 4) Frontend Production Deployment

Target server example: `192.168.1.109`

### 4.1 Update code

```bash
cd /home/miguel/FortiLink-Dash-Frontend
git fetch --all --tags
git checkout vX.Y.Z
```

### 4.2 Validate environment

Ensure `.env.local` contains:

- `NEXT_PUBLIC_API_URL=http://<backend-ip-or-domain>:8000`

### 4.3 Install/build/start

```bash
cd /home/miguel/FortiLink-Dash-Frontend
npm ci --no-audit --no-fund
npm run build
sudo systemctl restart fortilink-frontend
sudo systemctl status fortilink-frontend --no-pager
```

### 4.4 Validate frontend

```bash
curl -I http://127.0.0.1:9002
curl http://127.0.0.1:9002/api/fortigate/health
```

Expected: frontend responds and API rewrite returns backend health JSON.

## 5) End-to-End Validation (Required)

From a client machine:

- Open `http://<frontend-ip>:9002`
- Confirm dashboard loads
- Confirm live Forti data is visible
- Confirm critical actions are operational (non-destructive checks first)

## 6) Rollback Procedure

If release validation fails:

### Backend rollback

```bash
cd /home/miguel/FortiLink-Dash-Backend
git checkout <last-stable-tag-or-sha>
.venv/bin/pip install -r requirements.txt
sudo systemctl restart fortilink-backend
```

### Frontend rollback

```bash
cd /home/miguel/FortiLink-Dash-Frontend
git checkout <last-stable-tag-or-sha>
npm ci --no-audit --no-fund
npm run build
sudo systemctl restart fortilink-frontend
```

Re-run health checks after rollback.

## 7) Operations Checklist

- Services enabled on boot:
  - `systemctl is-enabled fortilink-backend`
  - `systemctl is-enabled fortilink-frontend`
- Services active:
  - `systemctl is-active fortilink-backend`
  - `systemctl is-active fortilink-frontend`
- Logs available for troubleshooting:
  - `journalctl -u fortilink-backend -n 200 --no-pager`
  - `journalctl -u fortilink-frontend -n 200 --no-pager`

## 8) Security Notes

- Never commit real tokens or passwords.
- Keep FortiGate API user trusthosts restricted to backend source IPs.
- Prefer private/VPN route from backend to FortiGate in production.
- Rotate API token after any accidental exposure.
