# FortiLink Dash - Transport TLS Hardening Report

## Scope

This document records the transport-security hardening work completed for:

- Segment A: Backend EC2 -> FortiGate API (FortiDDNS / HTTPS).
- Segment B: Frontend EC2 -> Backend EC2 (intra-VPC).

## Date

- 2026-05-09

## Repository changes (committed)

### Backend code and configuration templates

- `FortiLink-Dash-Backend/app/config.py`
  - Added TLS settings to `FortiGateConfig`:
    - `min_tls`
    - `tls_pin_sha256`
- `FortiLink-Dash-Backend/app/fortigate_client.py`
  - Added minimum TLS enforcement (`1.2` or `1.3`).
  - Added certificate fingerprint pinning (SHA-256).
  - Blocked insecure mode: `FORTIGATE_VERIFY_SSL=false` without `FORTIGATE_TLS_PIN_SHA256`.
- `FortiLink-Dash-Backend/.env.example`
  - Default `FORTIGATE_VERIFY_SSL=true`.
  - Added:
    - `FORTIGATE_MIN_TLS=1.2`
    - `FORTIGATE_TLS_PIN_SHA256=`
- `FortiLink-Dash-Backend/README.md`
  - Added TLS guidance for FortiGate (strict verification, pinning fallback, min TLS).

## Infrastructure/runtime changes applied on servers

> These changes were applied directly on EC2/FortiGate and are intentionally documented here for audit traceability.

### Segment A (Backend EC2 -> FortiGate)

- Captured FortiGate certificate SHA-256 fingerprint from backend EC2.
- Updated backend `.env.local`:
  - `FORTIGATE_VERIFY_SSL=false`
  - `FORTIGATE_MIN_TLS=1.2`
  - `FORTIGATE_TLS_PIN_SHA256=<current Forti cert SHA-256>`
  - `FORTIGATE_TOKEN_IN_QUERY=false`
- Restarted backend systemd service `fortilink-backend`.
- Verified backend endpoint:
  - `GET /api/fortigate/health` returned `reachable: true`.

### Segment B (Frontend EC2 -> Backend EC2)

- Generated internal CA and backend certificate on backend EC2:
  - CA: `internal-ca.crt` / `internal-ca.key`
  - Backend cert signed by CA with SAN for `10.0.100.120`.
- Enabled TLS in backend service (`uvicorn` with `--ssl-certfile` and `--ssl-keyfile`) on port `8000`.
- Copied internal CA certificate to frontend EC2.
- Updated frontend `.env.local`:
  - `NEXT_PUBLIC_API_URL=https://10.0.100.120:8000`
- Updated frontend systemd service `fortilink-frontend` with:
  - `NODE_EXTRA_CA_CERTS=/home/ubuntu/FortiLink-Dash/FortiLink-Dash-Frontend/certs/internal-ca.crt`
- Rebuilt frontend and restarted service.
- Verified end-to-end from frontend EC2:
  - TLS handshake succeeds to backend (`TLSv1.3` observed).
  - Certificate validated against internal CA and SAN IP match.
  - `GET /api/fortigate/health` via frontend rewrite returned HTTP 200.

## Security validation evidence summary

- Segment A:
  - FortiGate uses self-signed admin cert (`admin-server-cert "self-sign"`).
  - Certificate pinning now enforces server identity even when CA validation is not possible.
- Segment B:
  - Intra-VPC traffic migrated from HTTP to HTTPS with certificate validation.

## Remaining required action on FortiGate (manual)

HTTP management is still enabled on `wan1` in `allowaccess`. Disable it to remove cleartext management exposure:

```bash
config system interface
    edit "wan1"
        set allowaccess ping https ssh snmp fgfm radius-acct
    next
end
```

## Operational runbook notes

- If FortiGate certificate changes, update `FORTIGATE_TLS_PIN_SHA256` before/after rotation and restart backend.
- Keep `FORTIGATE_TOKEN_IN_QUERY=false` to avoid token leakage in URLs/logs.
- For internal CA rotation (Segment B):
  - Issue new backend cert from same/new CA.
  - Deploy new CA to frontend (`NODE_EXTRA_CA_CERTS` trust path).
  - Restart services and verify with `curl --cacert`.

