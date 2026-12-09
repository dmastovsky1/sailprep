import { isPast, planKey } from "./plan";
import type { Brief, Plan, SavedBrief } from "./types";

/** Pure list operations; the file I/O lives in cache.ts so these run in plain Node tests. */

export function upsert(list: SavedBrief[], plan: Plan, brief: Brief, now: string): SavedBrief[] {
  const key = planKey(plan);
  const rest = list.filter((s) => planKey(s.plan) !== key);
  return [{ plan, brief, savedAt: now, change: null }, ...rest];
}

export function remove(list: SavedBrief[], plan: Plan): SavedBrief[] {
  const key = planKey(plan);
  return list.filter((s) => planKey(s.plan) !== key);
}

export function prune(list: SavedBrief[], today: string): SavedBrief[] {
  return list.filter((s) => !isPast(s.plan, today));
}

export function sortByRace(list: SavedBrief[]): SavedBrief[] {
  return [...list].sort((a, b) =>
    `${a.plan.date} ${a.plan.start}`.localeCompare(`${b.plan.date} ${b.plan.start}`),
  );
}

export function parse(text: string | null): SavedBrief[] {
  if (!text) return [];
  try {
    const data: unknown = JSON.parse(text);
    return Array.isArray(data) ? (data as SavedBrief[]) : [];
  } catch {
    return [];
  }
}
