# FortiLink Dash - Frontend

Panel web (Next.js + TypeScript) para monitoreo y gestión de FortiGate. Consume la API del backend (`FortiLink-Dash-Backend`).

## Requisitos

- Node.js 18+
- Backend FortiLink-Dash-Backend accesible vía HTTP/HTTPS

## Instalación local

```bash
npm install
copy .env.example .env.local     # Windows
cp .env.example .env.local       # Linux/Mac
```

Edite `.env.local` con la URL donde está corriendo el backend.

## Ejecución

Desarrollo:

```bash
npm run dev
```

Por defecto abre en [http://localhost:9002](http://localhost:9002).

Producción:

```bash
npm run build
npm run start
```

## Variables de entorno

| Variable | Descripción |
|----------|-------------|
| `NEXT_PUBLIC_API_URL` | URL del backend (FortiGate, Cisco, SOC, auth). En AWS el build usa llamada directa al backend. |

## Rutas principales

| Ruta | Descripción |
|------|-------------|
| `/dashboard` | FortiGate + detalle clientes LAN (`directLanClients`) |
| `/dashboard/cisco` | Switch Catalyst + detalle clientes LAN (`lanClients`) |
| `/dashboard/datacenter` | Topología ISP → Forti → Cisco |
| `/dashboard/analytics` | Gráficos de tráfico |
| `/dashboard/soc/*` | Compliance, bloqueos y alertas §9 |
| (layout dashboard) | `SecurityAlertWatchdog` — popup + sirena sincronizados; Silenciar solo audio (`emergency-sound.ts`) |

## Despliegue en servidor

1. Clonar este repo en el servidor.
2. Crear `.env.local` (o `.env.production`) con `NEXT_PUBLIC_API_URL` apuntando al backend público.
3. Build y start:

```bash
npm ci
npm run build
npm run start -- -p 9002
```

4. (Opcional) Servir detrás de nginx/traefik como reverse proxy en el puerto deseado.
