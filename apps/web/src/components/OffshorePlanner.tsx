"use client";

import { useState } from "react";

import type { BoatClass, Passage, Venue, Waypoint } from "@/lib/types";

import { PassageView } from "./PassageView";
import { VenuePicker } from "./VenuePicker";

const field =
  "w-full min-w-0 rounded-lg border border-slate-300 bg-white px-2.5 py-2 shadow-sm outline-none focus:border-sea-500 focus:ring-2 focus:ring-sea-500/30 dark:border-slate-700 dark:bg-slate-900";

function tomorrowNoon(): string {
  const d = new Date(Date.now() + 864e5);
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}T12:00`;
}

/** Plan a passage: waypoints, departure and average speed in; the forecast along it out. */
export function OffshorePlanner({ boats }: { boats: BoatClass[] }) {
  const keelboats = boats.filter((b) => b.type === "keelboat");
  const [route, setRoute] = useState<Waypoint[]>([]);
  const [timezone, setTimezone] = useState(
    () => Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC",
  );
  const [departure, setDeparture] = useState(tomorrowNoon);
  const [boat, setBoat] = useState(
    keelboats.find((b) => b.key === "cr40")?.key ?? keelboats[0]?.key ?? "",
  );
  const [speed, setSpeed] = useState("7");
  const [status, setStatus] = useState<"idle" | "loading" | "error">("idle");
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<{ passage: Passage; route: Waypoint[] } | null>(null);
  const [pickerKey, setPickerKey] = useState(0);

  function add(v: Venue | null) {
    if (!v) return;
    if (!route.length && v.timezone !== "auto") setTimezone(v.timezone);
    setRoute((r) => [
      ...r,
      { name: v.name.split(",")[0], latitude: v.latitude, longitude: v.longitude },
    ]);
    setPickerKey((k) => k + 1);
  }

  const update = (i: number, patch: Partial<Waypoint>) =>
    setRoute((r) => r.map((w, j) => (j === i ? { ...w, ...patch } : w)));

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    if (route.length < 2) return setError("Add at least a start and a finish.");
    setError(null);
    setStatus("loading");
    const res = await fetch("/api/v1/offshore", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        waypoints: route,
        departure,
        timezone,
        boat,
        speed_kt: Number(speed),
      }),
    }).catch(() => null);
    if (!res?.ok) {
      const detail = await res?.json().catch(() => null);
      setError(
        typeof detail?.detail === "string"
          ? detail.detail
          : "Couldn't get the forecast. Try again in a minute.",
      );
      setStatus("error");
      return;
    }
    setResult({ passage: await res.json(), route });
    setStatus("idle");
  }

  return (
    <>
      <form
        onSubmit={submit}
        className="space-y-5 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6 dark:border-slate-800 dark:bg-slate-900"
      >
        <fieldset>
          <legend className="mb-1.5 text-sm font-medium">Route</legend>
          {route.map((w, i) => (
            <div key={i} className="mb-2 grid grid-cols-[1fr_5.5rem_5.5rem_1.25rem] gap-2">
              <input
                aria-label="Waypoint name"
                value={w.name}
                onChange={(e) => update(i, { name: e.target.value })}
                className={field}
              />
              <input
                aria-label="Latitude"
                type="number"
                step="0.01"
                value={w.latitude}
                onChange={(e) => update(i, { latitude: Number(e.target.value) })}
                className={field}
              />
              <input
                aria-label="Longitude"
                type="number"
                step="0.01"
                value={w.longitude}
                onChange={(e) => update(i, { longitude: Number(e.target.value) })}
                className={field}
              />
              <button
                type="button"
                aria-label="Remove waypoint"
                onClick={() => setRoute((r) => r.filter((_, j) => j !== i))}
                className="text-slate-400 hover:text-red-600"
              >
                ×
              </button>
            </div>
          ))}
          <VenuePicker key={pickerKey} onSelect={add} />
          <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
            Search for the start, any turning marks, and the finish, in order. Edit the coordinates
            to put a waypoint offshore.
          </p>
        </fieldset>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
          <div>
            <label htmlFor="departure" className="mb-1.5 block text-sm font-medium">
              Departure ({timezone})
            </label>
            <input
              id="departure"
              type="datetime-local"
              value={departure}
              onChange={(e) => setDeparture(e.target.value)}
              className={field}
              required
            />
          </div>
          <div>
            <label htmlFor="boat" className="mb-1.5 block text-sm font-medium">
              Boat
            </label>
            <select
              id="boat"
              value={boat}
              onChange={(e) => setBoat(e.target.value)}
              className={field}
            >
              {keelboats.map((b) => (
                <option key={b.key} value={b.key}>
                  {b.name}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label htmlFor="speed" className="mb-1.5 block text-sm font-medium">
              Average speed (kt)
            </label>
            <input
              id="speed"
              type="number"
              min={1}
              max={40}
              step={0.5}
              value={speed}
              onChange={(e) => setSpeed(e.target.value)}
              className={field}
              required
            />
          </div>
        </div>

        {error && (
          <p role="alert" className="text-sm text-red-600">
            {error}
          </p>
        )}
        <button
          type="submit"
          disabled={status === "loading"}
          className="w-full rounded-lg bg-sea-600 px-4 py-3 font-semibold text-white shadow-sm transition hover:bg-sea-700 disabled:opacity-60"
        >
          {status === "loading" ? "Forecasting the route…" : "Forecast the passage"}
        </button>
      </form>

      {result && <PassageView passage={result.passage} route={result.route} />}
    </>
  );
}
