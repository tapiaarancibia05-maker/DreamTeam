# FortiLink Dash - Informe de Endurecimiento TLS de Transporte

## Alcance

Este documento registra el trabajo de endurecimiento de seguridad en tránsito para:

- Tramo A: Backend EC2 -> API de FortiGate (FortiDDNS / HTTPS).
- Tramo B: Frontend EC2 -> Backend EC2 (intra-VPC).

## Fecha

- 2026-05-09

## Cambios en el repositorio (versionados)

### Código backend y plantillas de configuración

- `FortiLink-Dash-Backend/app/config.py`
  - Se agregaron parámetros TLS a `FortiGateConfig`:
    - `min_tls`
    - `tls_pin_sha256`
- `FortiLink-Dash-Backend/app/fortigate_client.py`
  - Se agregó enforcement de versión mínima TLS (`1.2` o `1.3`).
  - Se agregó pinning de huella de certificado (SHA-256).
  - Se bloqueó modo inseguro: `FORTIGATE_VERIFY_SSL=false` sin `FORTIGATE_TLS_PIN_SHA256`.
- `FortiLink-Dash-Backend/.env.example`
  - Se dejó por defecto `FORTIGATE_VERIFY_SSL=true`.
  - Se añadieron:
    - `FORTIGATE_MIN_TLS=1.2`
    - `FORTIGATE_TLS_PIN_SHA256=`
- `FortiLink-Dash-Backend/README.md`
  - Se agregó guía TLS para FortiGate (validación estricta, fallback con pinning, TLS mínimo).

## Cambios aplicados en infraestructura/ejecución

> Estos cambios se aplicaron directamente en EC2/FortiGate y se documentan para trazabilidad de auditoría.

### Tramo A (Backend EC2 -> FortiGate)

- Se obtuvo la huella SHA-256 del certificado del FortiGate desde la EC2 backend.
- Se actualizó `.env.local` del backend:
  - `FORTIGATE_VERIFY_SSL=false`
  - `FORTIGATE_MIN_TLS=1.2`
  - `FORTIGATE_TLS_PIN_SHA256=<SHA-256 actual del cert de Forti>`
  - `FORTIGATE_TOKEN_IN_QUERY=false`
- Se reinició el servicio systemd `fortilink-backend`.
- Se verificó endpoint backend:
  - `GET /api/fortigate/health` respondió con `reachable: true`.

### Tramo B (Frontend EC2 -> Backend EC2)

- Se generó una CA interna y certificado backend en la EC2 backend:
  - CA: `internal-ca.crt` / `internal-ca.key`
  - Certificado backend firmado por la CA con SAN para `10.0.100.120`.
- Se habilitó TLS en el servicio backend (`uvicorn` con `--ssl-certfile` y `--ssl-keyfile`) en puerto `8000`.
- Se copió el certificado de la CA interna a la EC2 frontend.
- Se actualizó `.env.local` del frontend:
  - `NEXT_PUBLIC_API_URL=https://10.0.100.120:8000`
- Se actualizó el servicio systemd `fortilink-frontend` con:
  - `NODE_EXTRA_CA_CERTS=/home/ubuntu/FortiLink-Dash/FortiLink-Dash-Frontend/certs/internal-ca.crt`
- Se reconstruyó frontend y se reinició servicio.
- Se verificó flujo end-to-end desde frontend EC2:
  - Handshake TLS exitoso hacia backend (`TLSv1.3` observado).
  - Certificado validado contra CA interna y coincidencia de SAN IP.
  - `GET /api/fortigate/health` vía rewrite del frontend respondió HTTP 200.

## Resumen de evidencias de validación de seguridad

- Tramo A:
  - FortiGate usa certificado de administración autofirmado (`admin-server-cert "self-sign"`).
  - El pinning de certificado fuerza identidad del servidor incluso cuando no es posible validar por CA pública.
- Tramo B:
  - El tráfico intra-VPC migró de HTTP a HTTPS con validación de certificado.

## Control temporal para endpoint de configuración (30 segundos)

Con el objetivo de reducir exposición de datos de configuración en cliente:

- Se agregó `POST /api/fortigate/config/session`:
  - Emite un `sessionToken` temporal (TTL 30s).
- Se cambió `GET /api/fortigate/config` para requerir:
  - `session` por query string (`/config?session=<token>`).
  - Si el token expira o no existe, la API rechaza el acceso.
- Se agregaron encabezados anti-cache en ambos endpoints:
  - `Cache-Control: no-store, no-cache, must-revalidate, max-age=0`
  - `Pragma: no-cache`
  - `Expires: 0`

### Comportamiento en frontend

- El frontend solicita primero sesión temporal y luego la configuración.
- La vista de configuración se oculta automáticamente a los 30 segundos.
- La descarga a `.txt` solo está habilitada durante esos 30 segundos.

## Acción pendiente obligatoria en FortiGate (manual)

La gestión por HTTP sigue habilitada en `wan1` (`allowaccess`). Se debe deshabilitar para eliminar exposición en texto plano:

```bash
config system interface
    edit "wan1"
        set allowaccess ping https ssh snmp fgfm radius-acct
    next
end
```

## Notas operacionales (runbook)

- Si cambia el certificado del FortiGate, actualizar `FORTIGATE_TLS_PIN_SHA256` antes/después de la rotación y reiniciar backend.
- Mantener `FORTIGATE_TOKEN_IN_QUERY=false` para evitar exposición de token en URL/logs.
- Para rotación de CA interna (Tramo B):
  - Emitir nuevo certificado backend con la misma o nueva CA.
  - Desplegar CA actualizada en frontend (`NODE_EXTRA_CA_CERTS`).
  - Reiniciar servicios y validar con `curl --cacert`.

