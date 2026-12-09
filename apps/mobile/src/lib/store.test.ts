import { describe, expect, it } from "vitest";

import { brief } from "./fixtures";
import { briefPath, planOf } from "./plan";
import { refreshAll } from "./refresh";
import { parse, prune, remove, sortByRace, upsert } from "./store";

const now = "2026-12-09T10:00:00Z";

describe("saved briefs", () => {
  it("replaces the same plan instead of duplicating it", () => {
    const plan = planOf(brief());
    const list = upsert(upsert([], plan, brief(), now), plan, brief({ wind_mean_kt: 20 }), now);
    expect(list).toHaveLength(1);
    expect(list[0].brief.conditions.wind_mean_kt).toBe(20);
    expect(remove(list, plan)).toEqual([]);
  });

  it("drops past races and sorts by start", () => {
    const old = planOf(brief({}, "2026-12-01"));
    const later = planOf(brief({}, "2026-12-20"));
    const soon = planOf(brief({}, "2026-12-12"));
    let list = upsert([], old, brief(), now);
    list = upsert(list, later, brief(), now);
    list = upsert(list, soon, brief(), now);
    const kept = sortByRace(prune(list, "2026-12-09"));
    expect(kept.map((s) => s.plan.date)).toEqual(["2026-12-12", "2026-12-20"]);
  });

  it("survives a corrupt cache file", () => {
    expect(parse("{not json")).toEqual([]);
    expect(parse(null)).toEqual([]);
  });

  it("pins the brief request to coordinates", () => {
    expect(briefPath(planOf(brief()))).toBe(
      "/api/v1/brief?venue=Newport&lat=41.49&lon=-71.31&boat=j70&date=2026-12-12&start=11%3A00&end=15%3A00",
    );
  });
});

describe("refreshAll", () => {
  it("keeps the old copy when offline and flags forecasts that moved", async () => {
    const a = planOf(brief());
    const b = planOf(brief({}, "2026-12-13"));
    const list = upsert(upsert([], a, brief(), now), b, brief(), now);
    const result = await refreshAll(list, async (plan) => {
      if (plan.date === "2026-12-13") throw new Error("offline");
      return brief({ wind_mean_kt: 18, wind_min_kt: 16, wind_max_kt: 21 });
    });
    expect(result.failed).toBe(1);
    expect(result.changes).toHaveLength(1);
    const moved = result.list.find((s) => s.plan.date === "2026-12-12");
    expect(moved?.change).toContain("wind now 16–21 kt");
    expect(result.list.find((s) => s.plan.date === "2026-12-13")?.brief).toEqual(brief());
  });
});
