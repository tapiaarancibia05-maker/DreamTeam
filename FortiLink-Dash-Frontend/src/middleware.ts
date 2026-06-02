import { NextResponse } from 'next/server';
import type { NextRequest } from 'next/server';

const DEFAULT_HOME = '/dashboard/analytics';

export function middleware(request: NextRequest) {
  const token = request.cookies.get('fortilink_token')?.value;
  const { pathname } = request.nextUrl;

  if (pathname.startsWith('/dashboard')) {
    if (!token) {
      const login = new URL('/login', request.url);
      login.searchParams.set('next', pathname);
      return NextResponse.redirect(login);
    }
    return NextResponse.next();
  }

  if (pathname === '/login' && token) {
    return NextResponse.redirect(new URL(DEFAULT_HOME, request.url));
  }

  return NextResponse.next();
}

export const config = {
  matcher: ['/dashboard/:path*', '/login'],
};
