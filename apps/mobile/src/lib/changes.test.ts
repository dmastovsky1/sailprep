import { describe, expect, it } from "vitest";

import { briefChange } from "./changes";
import { brief } from "./fixtures";

describe("briefChange", () => {
  it("ignores small moves", () => {
    expect(briefChange(brief(), brief({ wind_mean_kt: 14, direction_mean_deg: 240 }))).toBeNull();
  });

  it("reports a wind speed change with the new range", () => {
    const after = brief({ wind_mean_kt: 17, wind_min_kt: 15, wind_max_kt: 20 });
    expect(briefChange(brief(), after)).toBe("Newport 2026-12-12: wind now 15–20 kt (was 10–14).");
  });

  it("reports gusts only when the mean held", () => {
    expect(briefChange(brief(), brief({ gust_max_kt: 24 }))).toContain("gusts now to 24 kt");
  });

  it("names the shift across north", () => {
    const before = brief({ direction_mean_deg: 350, direction_label: "N" });
    const after = brief({ direction_mean_deg: 20, direction_label: "NNE" });
    expect(briefChange(before, after)).toContain("direction veered 30° to NNE");
  });

  it("calls an anticlockwise shift backed", () => {
    expect(
      briefChange(brief(), brief({ direction_mean_deg: 190, direction_label: "S" })),
    ).toContain("backed 35°");
  });
});
