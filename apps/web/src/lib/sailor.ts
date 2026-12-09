// A random key kept in a cookie on this device stands in for an account: it lets the API
// remember your boat, venues and sailing log without a sign-in. Clearing cookies starts afresh.

export const SAILOR_COOKIE = "sailprep_key";
const TEN_YEARS = 60 * 60 * 24 * 365 * 10;

function readCookie(): string | null {
  const match = document.cookie.match(new RegExp(`(?:^|; )${SAILOR_COOKIE}=([^;]+)`));
  return match ? decodeURIComponent(match[1]) : null;
}

/** This device's sailor key, created on first use. Browser only. */
export function sailorKey(): string {
  let key = readCookie();
  if (!key) {
    key = crypto.randomUUID().replaceAll("-", "") + crypto.randomUUID().replaceAll("-", "");
    document.cookie = `${SAILOR_COOKIE}=${key}; Max-Age=${TEN_YEARS}; Path=/; SameSite=Lax`;
  }
  return key;
}

/** fetch() to the API as this sailor. */
export function sailorFetch(path: string, init: RequestInit = {}): Promise<Response> {
  const headers = new Headers(init.headers);
  headers.set("X-Sailor-Key", sailorKey());
  if (init.body) headers.set("Content-Type", "application/json");
  return fetch(path, { ...init, headers });
}
