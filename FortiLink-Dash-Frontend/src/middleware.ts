import { NextResponse } from 'next/server';
import type { NextRequest } from 'next/server';
import { canAccessPathWithPermissions } from '@/lib/auth/route-permissions';

const COOKIE_TOKEN = 'fortilink_token';
const COOKIE_PERMS = 'fortilink_perms';
const COOKIE_HOME = 'fortilink_home';
const DEFAULT_HOME = '/dashboard/analytics';

function readPermsCookie(request: NextRequest): string[] {
  const raw = request.cookies.get(COOKIE_PERMS)?.value;
  if (!raw) return [];
  try {
    return decodeURIComponent(raw)
      .split('|')
      .map((p) => p.trim())
      .filter(Boolean);
  } catch {
    return [];
  }
}

function readHomeCookie(request: NextRequest): string {
  const raw = request.cookies.get(COOKIE_HOME)?.value;
  if (!raw) return DEFAULT_HOME;
  try {
    return decodeURIComponent(raw);
  } catch {
    return DEFAULT_HOME;
  }
}

export function middleware(request: NextRequest) {
  const token = request.cookies.get(COOKIE_TOKEN)?.value;
  const { pathname } = request.nextUrl;

  if (pathname.startsWith('/dashboard')) {
    if (!token) {
      const login = new URL('/login', request.url);
      login.searchParams.set('next', pathname);
      return NextResponse.redirect(login);
    }
    const perms = readPermsCookie(request);
    if (perms.length > 0 && !canAccessPathWithPermissions(perms, pathname)) {
      const home = readHomeCookie(request);
      return NextResponse.redirect(new URL(home, request.url));
    }
    return NextResponse.next();
  }

  if (pathname === '/login' && token) {
    const home = readHomeCookie(request);
    return NextResponse.redirect(new URL(home, request.url));
  }

  return NextResponse.next();
}

export const config = {
  matcher: ['/dashboard/:path*', '/login'],
};
