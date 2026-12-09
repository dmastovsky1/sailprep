import { briefChange } from "./changes";
import type { Brief, Plan, SavedBrief } from "./types";

export interface RefreshResult {
  list: SavedBrief[];
  /** Sentences for the forecasts that moved, one per brief, ready for a notification. */
  changes: string[];
  failed: number;
}

/**
 * Re-fetch every saved brief. A failed fetch keeps the old copy, so the phone always has
 * something to show offline; a change is remembered until the sailor opens that brief.
 */
export async function refreshAll(
  list: SavedBrief[],
  fetchBrief: (plan: Plan) => Promise<Brief>,
): Promise<RefreshResult> {
  const changes: string[] = [];
  let failed = 0;
  const next = await Promise.all(
    list.map(async (saved) => {
      try {
        const brief = await fetchBrief(saved.plan);
        const change = briefChange(saved.brief, brief);
        if (change) changes.push(change);
        return { ...saved, brief, change: change ?? saved.change };
      } catch {
        failed += 1;
        return saved;
      }
    }),
  );
  return { list: next, changes, failed };
}
