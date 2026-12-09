import { describe, expect, it } from "vitest";

import {
  agreement,
  blendLabel,
  briefSearch,
  clockLabel,
  correctionLabel,
  dayHourLabel,
  durationLabel,
  hourLabel,
  longDate,
  parseBriefQuery,
  planOf,
  timeLabel,
} from "./format";
import type { Brief, Hour, ModelRun } from "./types";

describe("briefSearch / parseBriefQuery", () => {
  it("round-trips a brief query, dropping empty coordinates", () => {
    const q = { venue: "Newport", boat: "j70", date: "2026-07-18", start: "11:00", end: "16:00" };
    const s = briefSearch(q);
    expect(s).toBe("venue=Newport&boat=j70&date=2026-07-18&start=11%3A00&end=16%3A00");
    const back = parseBriefQuery(Object.fromEntries(new URLSearchParams(s)));
    expect(back).toEqual({ ...q, lat: undefined, lon: undefined });
  });

  it("rejects a missing or malformed date", () => {
    expect(parseBriefQuery({ venue: "X", boat: "j70" })).toBeNull();
    expect(parseBriefQuery({ venue: "X", boat: "j70", date: "18/07/2026" })).toBeNull();
  });

  it("defaults the race window", () => {
    expect(parseBriefQuery({ venue: "X", boat: "j70", date: "2026-07-18" })).toMatchObject({
      start: "11:00",
      end: "16:00",
    });
  });
});

describe("time labels", () => {
  it.each([
    ["2026-07-18T00:00", "12 am"],
    ["2026-07-18T09:00", "9 am"],
    ["2026-07-18T12:00", "noon"],
    ["2026-07-18T14:00", "2 pm"],
  ])("hourLabel(%s) = %s", (iso, label) => expect(hourLabel(iso)).toBe(label));

  it("clockLabel keeps minutes only when present", () => {
    expect(clockLabel("14:00:00")).toBe("2 pm");
    expect(clockLabel("14:30")).toBe("2:30 pm");
    expect(clockLabel("12:15")).toBe("12:15 pm");
  });

  it("longDate does not drift across timezones", () => {
    expect(longDate("2026-07-18")).toBe("Saturday 18 July 2026");
  });
});

describe("pdfFilename", async () => {
  const { pdfFilename } = await import("./pdf/filename");
  it("slugs the first part of the venue name", () => {
    const brief = { venue: { name: "Newport, Rhode Island, United States" }, date: "2026-07-18" };
    expect(pdfFilename(brief as never)).toBe("sailprep-newport-2026-07-18.pdf");
  });
  it("falls back when the name has no usable characters", () => {
    expect(pdfFilename({ venue: { name: "???" }, date: "2026-07-18" } as never)).toBe(
      "sailprep-brief-2026-07-18.pdf",
    );
  });
});

describe("planOf", () => {
  it("pins a brief's plan to its coordinates and trims seconds", () => {
    const brief = {
      venue: { name: "Newport", latitude: 41.49, longitude: -71.33, timezone: "America/New_York" },
      boat: { key: "j70" },
      date: "2026-07-18",
      start: "11:00:00",
      end: "16:00:00",
    } as Brief;
    expect(planOf(brief)).toEqual({
      venue: "Newport",
      boat: "j70",
      date: "2026-07-18",
      start: "11:00",
      end: "16:00",
      lat: "41.49",
      lon: "-71.33",
    });
  });
});

describe("agreement", () => {
  const hour = (min: number, max: number, models = 3, in_race_window = true) =>
    ({ in_race_window, models, wind_min_kt: min, wind_max_kt: max }) as Hour;

  it("grades the widest spread inside the race window", () => {
    expect(agreement([hour(10, 12), hour(10, 13)]).label).toBe("Models agree");
    expect(agreement([hour(10, 12), hour(10, 15)])).toEqual({
      label: "Some disagreement",
      detail: "models within 5 kt",
    });
    expect(agreement([hour(8, 16)]).label).toBe("Models disagree");
  });

  it("ignores hours outside the window and single-model data", () => {
    expect(agreement([hour(10, 11), hour(0, 30, 3, false)]).label).toBe("Models agree");
    expect(agreement([hour(10, 10, 1)]).label).toBe("One model");
  });
});

describe("correctionLabel", () => {
  it("describes speed and direction changes, ignoring tiny ones", () => {
    expect(correctionLabel(2.14, 4)).toBe("2.1 kt more wind and 4° right");
    expect(correctionLabel(-1, -1)).toBe("1.0 kt less wind");
    expect(correctionLabel(0.2, -6)).toBe("6° left");
    expect(correctionLabel(0.1, 1)).toBe("a small adjustment");
  });
});

describe("timeLabel / blendLabel", () => {
  it("shows minutes only when needed", () => {
    expect(timeLabel("2026-07-18T13:42:00")).toBe("1:42 pm");
    expect(timeLabel("2026-07-18T00:00:00")).toBe("12 am");
  });

  it("names the best model once at least two are rated", () => {
    const m = (name: string, error_kt: number | null, weight: number) =>
      ({ name, error_kt, weight }) as ModelRun;
    expect(blendLabel([m("GFS", 1.2, 0.8), m("ICON", null, 1)])).toBeNull();
    expect(blendLabel([m("GFS", 1.2, 0.6), m("ECMWF", 0.4, 1.4)])).toBe(
      "Blend weighted toward ECMWF, the most accurate model here (average error: ECMWF ±0.4 kt, GFS ±1.2 kt).",
    );
  });
});

describe("passage labels", () => {
  it("names the day and hour, and durations in days and hours", () => {
    expect(dayHourLabel("2026-06-19T13:00:00")).toBe("Fri 1 pm");
    expect(durationLabel("2026-06-19T13:00:00", "2026-06-23T07:22:00")).toBe("3 days 18 h");
    expect(durationLabel("2026-06-19T13:00:00", "2026-06-20T07:00:00")).toBe("18 h");
  });
});
