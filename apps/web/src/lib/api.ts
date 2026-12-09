import { cookies } from "next/headers";

import { briefSearch } from "./format";
import { SAILOR_COOKIE } from "./sailor";
import type { BoatClass, Brief, BriefQuery } from "./types";

// Server-side calls go straight to the API; the browser uses the /api/v1 rewrite instead.
const API_URL = process.env.SAILPREP_API_URL ?? "http://localhost:8000";

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
  }
}

async function get<T>(path: string, revalidate: number, personal = false): Promise<T> {
  // A sailor's own logs can adjust their brief, so personal requests skip the shared cache.
  const key = personal ? (await cookies()).get(SAILOR_COOKIE)?.value : undefined;
  const res = key
    ? await fetch(`${API_URL}${path}`, { headers: { "X-Sailor-Key": key }, cache: "no-store" })
    : await fetch(`${API_URL}${path}`, { next: { revalidate } });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    const detail = typeof body.detail === "string" ? body.detail : res.statusText;
    throw new ApiError(res.status, detail);
  }
  return res.json() as Promise<T>;
}

export function getBoatClasses(): Promise<BoatClass[]> {
  return get("/api/v1/boat-classes", 3600);
}

/** Forecasts refresh hourly at most, so a brief is cached for 10 minutes. */
export function getBrief(q: BriefQuery): Promise<Brief> {
  return get(`/api/v1/brief?${briefSearch(q)}`, 600, true);
}

/** A saved brief behind a short link, rebuilt from the latest forecast. */
export function getSavedBrief(id: string): Promise<Brief> {
  return get(`/api/v1/briefs/${encodeURIComponent(id)}`, 600, true);
}
