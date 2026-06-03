import { permissionsListForUser, homeRouteForUser } from './route-permissions';
import type { DashboardUser } from './types';

const TOKEN_KEY = 'fortilink_auth_token';
const USER_KEY = 'fortilink_auth_user';
const COOKIE_TOKEN = 'fortilink_token';
const COOKIE_PERMS = 'fortilink_perms';
const COOKIE_HOME = 'fortilink_home';
const MAX_AGE_SEC = 12 * 60 * 60;

function setCookie(name: string, value: string): void {
  document.cookie = `${name}=${encodeURIComponent(value)}; path=/; max-age=${MAX_AGE_SEC}; SameSite=Lax`;
}

function clearCookie(name: string): void {
  document.cookie = `${name}=; path=/; max-age=0; SameSite=Lax`;
}

export function getStoredToken(): string | null {
  if (typeof window === 'undefined') return null;
  return localStorage.getItem(TOKEN_KEY);
}

export function getStoredUser(): DashboardUser | null {
  if (typeof window === 'undefined') return null;
  const raw = localStorage.getItem(USER_KEY);
  if (!raw) return null;
  try {
    return JSON.parse(raw) as DashboardUser;
  } catch {
    return null;
  }
}

export function persistAuth(token: string, user: DashboardUser): void {
  localStorage.setItem(TOKEN_KEY, token);
  localStorage.setItem(USER_KEY, JSON.stringify(user));
  const perms = permissionsListForUser(user).join('|');
  const home = homeRouteForUser(user);
  setCookie(COOKIE_TOKEN, token);
  setCookie(COOKIE_PERMS, perms);
  setCookie(COOKIE_HOME, home);
}

export function clearAuth(): void {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(USER_KEY);
  clearCookie(COOKIE_TOKEN);
  clearCookie(COOKIE_PERMS);
  clearCookie(COOKIE_HOME);
}
