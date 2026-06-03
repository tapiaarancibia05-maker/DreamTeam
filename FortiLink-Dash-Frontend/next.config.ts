import type { NextConfig } from 'next';

// URL pública del backend FastAPI. En producción debe apuntar al servidor público del backend,
// por ejemplo: https://api.midominio.com
const apiBase = (process.env.NEXT_PUBLIC_API_URL ?? 'http://127.0.0.1:8000').replace(/\/$/, '');

const nextConfig: NextConfig = {
  async rewrites() {
    return [
      {
        source: '/api/fortigate/:path*',
        destination: `${apiBase}/api/fortigate/:path*`,
      },
      {
        source: '/api/users/:path*',
        destination: `${apiBase}/api/users/:path*`,
      },
      {
        source: '/api/users',
        destination: `${apiBase}/api/users`,
      },
      {
        source: '/api/analytics/:path*',
        destination: `${apiBase}/api/analytics/:path*`,
      },
      {
        source: '/api/auth/:path*',
        destination: `${apiBase}/api/auth/:path*`,
      },
      {
        source: '/api/dashboard-users/:path*',
        destination: `${apiBase}/api/dashboard-users/:path*`,
      },
      {
        source: '/api/dashboard-users',
        destination: `${apiBase}/api/dashboard-users`,
      },
      {
        source: '/api/soc/:path*',
        destination: `${apiBase}/api/soc/:path*`,
      },
    ];
  },
};

export default nextConfig;
