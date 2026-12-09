"use client";

import {
  Area,
  CartesianGrid,
  ComposedChart,
  Line,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { dayHourLabel, durationLabel, longDate, round } from "@/lib/format";
import type { Passage, Waypoint } from "@/lib/types";

import { RouteMap } from "./RouteMap";

function Tile({ label, value, sub }: { label: string; value: string; sub?: string }) {
  return (
    <div className="rounded-xl border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900">
      <div className="text-xs font-medium tracking-wide text-slate-500 uppercase dark:text-slate-400">
        {label}
      </div>
      <div className="mt-1 text-xl font-semibold tabular-nums">{value}</div>
      {sub && <div className="mt-0.5 text-sm text-slate-500 dark:text-slate-400">{sub}</div>}
    </div>
  );
}

/** The forecast along a passage: where the boat should be, and the weather there and then. */
export function PassageView({ passage, route }: { passage: Passage; route: Waypoint[] }) {
  const known = passage.samples.filter((s) => s.wind_speed_kt !== null);
  const winds = known.map((s) => s.wind_speed_kt!);
  const data = known.map((s) => ({
    label: dayHourLabel(s.time),
    wind: Math.round(s.wind_speed_kt!),
    gust: Math.round(s.wind_gust_kt ?? s.wind_speed_kt!),
    range: [Math.round(s.wind_min_kt ?? 0), Math.round(s.wind_max_kt ?? 0)],
    nm: Math.round(s.distance_nm),
  }));

  return (
    <article className="mt-10">
      <h2 className="text-2xl font-bold tracking-tight">
        {route[0]?.name} to {route[route.length - 1]?.name}
      </h2>
      <p className="mt-1 text-slate-600 dark:text-slate-400">
        {passage.boat.name} · leaving {longDate(passage.departure.slice(0, 10))},{" "}
        {dayHourLabel(passage.departure)} ({passage.timezone})
      </p>

      <div className="mt-6 grid grid-cols-2 gap-3 sm:grid-cols-4">
        <Tile label="Distance" value={`${Math.round(passage.distance_nm)} nm`} />
        <Tile
          label="Time at sea"
          value={durationLabel(passage.departure, passage.arrival)}
          sub={`arrive ${dayHourLabel(passage.arrival)}`}
        />
        <Tile
          label="Wind"
          value={
            winds.length ? `${round(Math.min(...winds))}–${round(Math.max(...winds))} kt` : "–"
          }
        />
        <Tile
          label="Gusts"
          value={
            known.length ? `${round(Math.max(...known.map((s) => s.wind_gust_kt ?? 0)))} kt` : "–"
          }
        />
      </div>

      <section className="mt-8">
        <h3 className="mb-3 text-lg font-semibold">Heads-ups</h3>
        {passage.heads_ups.length ? (
          <ul className="space-y-2">
            {passage.heads_ups.map((n) => (
              <li
                key={n}
                className="rounded-xl border border-amber-200 bg-amber-50 p-3 text-sm leading-relaxed dark:border-amber-900/60 dark:bg-amber-950/40"
              >
                {n}
              </li>
            ))}
          </ul>
        ) : (
          <p className="text-sm text-slate-600 dark:text-slate-400">
            Nothing unusual forecast along the route.
          </p>
        )}
      </section>

      <section className="mt-8">
        <h3 className="mb-3 text-lg font-semibold">Wind along the route</h3>
        <div className="h-64 rounded-xl border border-slate-200 bg-white p-4 text-slate-500 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-400">
          <ResponsiveContainer>
            <ComposedChart data={data} margin={{ top: 8, right: 8, bottom: 0, left: -16 }}>
              <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.12} vertical={false} />
              <XAxis
                dataKey="label"
                tick={{ fontSize: 11, fill: "currentColor" }}
                tickLine={false}
                axisLine={false}
                interval="preserveStartEnd"
                minTickGap={40}
              />
              <YAxis
                tick={{ fontSize: 12, fill: "currentColor" }}
                tickLine={false}
                axisLine={false}
                unit=" kt"
                width={56}
              />
              <Tooltip
                contentStyle={{ borderRadius: 8, fontSize: 13 }}
                formatter={(v: number | number[], name: string) => [
                  Array.isArray(v) ? `${v[0]}–${v[1]} kt` : `${v} kt`,
                  { wind: "Wind", gust: "Gusts", range: "Model range" }[name] ?? name,
                ]}
                labelFormatter={(l, p) => `${l}${p?.[0] ? ` · ${p[0].payload.nm} nm in` : ""}`}
              />
              <Area
                dataKey="range"
                stroke="none"
                fill="#1b84b3"
                fillOpacity={0.18}
                isAnimationActive={false}
              />
              <Line
                dataKey="gust"
                stroke="#94a3b8"
                strokeDasharray="4 3"
                dot={false}
                isAnimationActive={false}
              />
              <Line
                dataKey="wind"
                stroke="#1b84b3"
                strokeWidth={2.5}
                dot={false}
                isAnimationActive={false}
              />
            </ComposedChart>
          </ResponsiveContainer>
        </div>
      </section>

      <section className="mt-8">
        <h3 className="mb-3 text-lg font-semibold">By watch</h3>
        <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
          <table className="w-full text-sm whitespace-nowrap tabular-nums">
            <thead className="bg-slate-50 text-left text-xs text-slate-500 uppercase dark:bg-slate-800/60 dark:text-slate-400">
              <tr>
                <th className="px-3 py-2 font-medium">Watch</th>
                <th className="px-3 py-2 font-medium">Wind</th>
                <th className="px-3 py-2 font-medium">Gusts</th>
                <th className="px-3 py-2 font-medium">From</th>
                <th className="px-3 py-2 font-medium">Waves</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {passage.watches.map((w) => (
                <tr key={w.start}>
                  <td className="px-3 py-2 font-medium">{dayHourLabel(w.start)}</td>
                  <td className="px-3 py-2">
                    {round(w.wind_min_kt) === round(w.wind_max_kt)
                      ? `${round(w.wind_max_kt)} kt`
                      : `${round(w.wind_min_kt)}–${round(w.wind_max_kt)} kt`}
                  </td>
                  <td className="px-3 py-2">{round(w.gust_max_kt)} kt</td>
                  <td className="px-3 py-2">{w.direction_label}</td>
                  <td className="px-3 py-2">
                    {w.wave_max_m != null ? `${w.wave_max_m.toFixed(1)} m` : "–"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section className="mt-8">
        <h3 className="mb-3 text-lg font-semibold">Route</h3>
        <RouteMap route={route} samples={passage.samples} />
      </section>

      <p className="mt-6 text-xs text-slate-500 dark:text-slate-400">
        Forecast from {passage.provider} at each position the boat should reach at your planned
        average speed. Times are {passage.timezone}. A forecast for your plan, not routing advice.
      </p>
    </article>
  );
}
