"use client";

import { useCallback, useEffect, useState } from "react";

import { hourLabel } from "@/lib/format";
import { sailorFetch } from "@/lib/sailor";
import type { Observation, Venue } from "@/lib/types";

import { useMe } from "./useMe";
import { VenuePicker } from "./VenuePicker";

const POINTS = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"];
const HOURS = Array.from({ length: 17 }, (_, i) => `${String(i + 5).padStart(2, "0")}:00`);
const GRID = "grid grid-cols-[5rem_1fr_1fr_4.25rem_1.25rem] gap-2";

const field =
  "w-full min-w-0 rounded-lg border border-slate-300 bg-white px-2 py-2 shadow-sm outline-none focus:border-sea-500 focus:ring-2 focus:ring-sea-500/30 dark:border-slate-700 dark:bg-slate-900";

interface Row {
  time: string;
  wind: string;
  gust: string;
  dir: string;
}

function today(): string {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}

const blank = (time: string): Row => ({ time, wind: "", gust: "", dir: "SW" });

/** End-of-day log: what the wind actually did, so future briefs for this venue get sharper. */
export function LogForm() {
  const { me } = useMe();
  const [venue, setVenue] = useState<Venue | null>(null);
  const [date, setDate] = useState(today);
  const [rows, setRows] = useState<Row[]>([blank("11:00"), blank("13:00"), blank("15:00")]);
  const [notes, setNotes] = useState("");
  const [shared, setShared] = useState(false);
  const [status, setStatus] = useState<"idle" | "saving" | "saved" | "error">("idle");
  const [error, setError] = useState<string | null>(null);
  const [log, setLog] = useState<Observation[]>([]);

  const loadLog = useCallback(() => {
    sailorFetch("/api/v1/me/observations")
      .then((r) => (r.ok ? r.json() : []))
      .then(setLog)
      .catch(() => {});
  }, []);
  useEffect(loadLog, [loadLog]);

  const update = (i: number, patch: Partial<Row>) =>
    setRows((rs) => rs.map((r, j) => (j === i ? { ...r, ...patch } : r)));

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    if (!venue) return setError("Pick the venue you sailed at.");
    const filled = rows.filter((r) => r.wind !== "");
    if (!filled.length) return setError("Add at least one wind reading.");
    setError(null);
    setStatus("saving");
    const res = await sailorFetch("/api/v1/observations", {
      method: "POST",
      body: JSON.stringify({
        venue,
        date,
        notes: notes || null,
        shared,
        readings: filled.map((r) => ({
          time: r.time,
          wind_speed_kt: Number(r.wind),
          wind_gust_kt: r.gust === "" ? null : Number(r.gust),
          wind_direction_deg: POINTS.indexOf(r.dir) * 45,
        })),
      }),
    }).catch(() => null);
    if (!res?.ok) {
      setStatus("error");
      return;
    }
    setStatus("saved");
    setRows([blank("11:00"), blank("13:00"), blank("15:00")]);
    setNotes("");
    loadLog();
  }

  async function remove(id: number) {
    await sailorFetch(`/api/v1/observations/${id}`, { method: "DELETE" }).catch(() => {});
    loadLog();
  }

  return (
    <>
      <form
        onSubmit={submit}
        className="space-y-5 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6 dark:border-slate-800 dark:bg-slate-900"
      >
        <div>
          <label htmlFor="venue" className="mb-1.5 block text-sm font-medium">
            Where did you sail?
          </label>
          <VenuePicker onSelect={setVenue} recent={me.venues} />
        </div>
        <div>
          <label htmlFor="date" className="mb-1.5 block text-sm font-medium">
            Day
          </label>
          <input
            id="date"
            type="date"
            value={date}
            onChange={(e) => setDate(e.target.value)}
            className={`${field} sm:w-48`}
            required
          />
        </div>

        <fieldset>
          <legend className="mb-1.5 text-sm font-medium">What the wind did</legend>
          <div className={`${GRID} text-xs text-slate-500 dark:text-slate-400`}>
            <span>Time</span>
            <span>Wind kt</span>
            <span>Gusts kt</span>
            <span>From</span>
            <span />
          </div>
          {rows.map((r, i) => (
            <div key={i} className={`mt-2 ${GRID}`}>
              <select
                aria-label="Time"
                value={r.time}
                onChange={(e) => update(i, { time: e.target.value })}
                className={field}
              >
                {HOURS.map((h) => (
                  <option key={h} value={h}>
                    {hourLabel(`2000-01-01T${h}`)}
                  </option>
                ))}
              </select>
              <input
                type="number"
                inputMode="decimal"
                min={0}
                max={100}
                aria-label="Wind in knots"
                value={r.wind}
                onChange={(e) => update(i, { wind: e.target.value })}
                className={field}
              />
              <input
                type="number"
                inputMode="decimal"
                min={0}
                max={120}
                aria-label="Gusts in knots"
                value={r.gust}
                onChange={(e) => update(i, { gust: e.target.value })}
                className={field}
              />
              <select
                aria-label="Wind direction"
                value={r.dir}
                onChange={(e) => update(i, { dir: e.target.value })}
                className={field}
              >
                {POINTS.map((p) => (
                  <option key={p}>{p}</option>
                ))}
              </select>
              <button
                type="button"
                aria-label="Remove this reading"
                onClick={() => setRows((rs) => rs.filter((_, j) => j !== i))}
                className="text-slate-400 hover:text-red-600"
              >
                ×
              </button>
            </div>
          ))}
          <button
            type="button"
            onClick={() => setRows((rs) => [...rs, blank("17:00")])}
            className="mt-2 text-sm font-medium text-sea-600 underline dark:text-sea-100"
          >
            Add a reading
          </button>
        </fieldset>

        <div>
          <label htmlFor="notes" className="mb-1.5 block text-sm font-medium">
            Notes <span className="font-normal text-slate-500">(optional)</span>
          </label>
          <textarea
            id="notes"
            rows={2}
            maxLength={1000}
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            placeholder="e.g. Sea breeze filled in from the south around 1 pm"
            className={field}
          />
        </div>

        <label className="flex items-start gap-3 text-sm">
          <input
            type="checkbox"
            checked={shared}
            onChange={(e) => setShared(e.target.checked)}
            className="mt-0.5 h-4 w-4 accent-sea-600"
          />
          <span>
            <span className="font-medium">Share with sailors at this venue</span>
            <span className="block text-slate-500 dark:text-slate-400">
              Off: your log only sharpens your own briefs. On: it helps everyone&apos;s, without
              your name.
            </span>
          </span>
        </label>

        {error && (
          <p role="alert" className="text-sm text-red-600">
            {error}
          </p>
        )}
        {status === "error" && (
          <p role="alert" className="text-sm text-red-600">
            Couldn&apos;t save your log. Try again in a minute.
          </p>
        )}
        {status === "saved" && (
          <p role="status" className="text-sm text-emerald-700 dark:text-emerald-400">
            Saved. Future briefs here will learn from it once there are a few days logged.
          </p>
        )}

        <button
          type="submit"
          disabled={status === "saving"}
          className="w-full rounded-lg bg-sea-600 px-4 py-3 font-semibold text-white shadow-sm transition hover:bg-sea-700 disabled:opacity-60"
        >
          {status === "saving" ? "Saving…" : "Save the day"}
        </button>
      </form>

      {log.length > 0 && (
        <section className="mt-8">
          <h2 className="mb-3 text-lg font-semibold">Your log</h2>
          <ul className="divide-y divide-slate-100 rounded-xl border border-slate-200 bg-white text-sm dark:divide-slate-800 dark:border-slate-800 dark:bg-slate-900">
            {log.map((o) => (
              <li key={o.id} className="flex items-center gap-3 px-3 py-2 tabular-nums">
                <span className="w-24 shrink-0 text-slate-500 dark:text-slate-400">
                  {o.time.slice(5, 10)} {hourLabel(o.time)}
                </span>
                <span className="min-w-0 flex-1 truncate">{o.venue.split(",")[0]}</span>
                <span>
                  {Math.round(o.wind_speed_kt)}
                  {o.wind_gust_kt != null && `–${Math.round(o.wind_gust_kt)}`} kt{" "}
                  {POINTS[Math.round(o.wind_direction_deg / 45) % 8]}
                </span>
                <span className="w-14 text-xs text-slate-500">
                  {o.shared ? "shared" : "private"}
                </span>
                <button
                  type="button"
                  onClick={() => remove(o.id)}
                  aria-label="Delete this reading"
                  className="text-slate-400 hover:text-red-600"
                >
                  ×
                </button>
              </li>
            ))}
          </ul>
        </section>
      )}
    </>
  );
}
