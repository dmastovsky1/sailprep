"use client";

import { useState } from "react";
import {
  Area,
  CartesianGrid,
  ComposedChart,
  Line,
  ReferenceArea,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { hourLabel } from "@/lib/format";
import type { Hour, ModelRun } from "@/lib/types";

interface Props {
  hours: Hour[];
  models: ModelRun[];
  heavyAirKt: number;
}

const MODEL_COLOURS: Record<string, string> = {
  gfs: "#e0703a",
  ecmwf: "#7c5cc4",
  icon: "#2f9e6e",
  hrrr: "#c2417a",
};

/** Consensus wind and gusts across the day, the range the models span, and the race window. */
export function WindChart({ hours, models, heavyAirKt }: Props) {
  const [showModels, setShowModels] = useState(false);
  // Show 7 am to 7 pm: enough context around a typical race day without crowding phones.
  const shown = hours.filter((h) => {
    const hr = Number(h.time.slice(11, 13));
    return hr >= 7 && hr <= 19;
  });
  const byModel = Object.fromEntries(
    models.map((m) => [m.key, new Map(m.hours.map((h) => [h.time, h.wind_speed_kt]))]),
  );
  const data = shown.map((h) => ({
    label: hourLabel(h.time),
    wind: Math.round(h.wind_speed_kt),
    gust: Math.round(h.wind_gust_kt),
    range: [Math.round(h.wind_min_kt), Math.round(h.wind_max_kt)],
    dir: h.direction_label,
    ...Object.fromEntries(models.map((m) => [m.key, byModel[m.key].get(h.time)])),
  }));
  const names: Record<string, string> = {
    wind: "Consensus",
    gust: "Gusts",
    range: "Model range",
    ...Object.fromEntries(models.map((m) => [m.key, m.name])),
  };
  const inWindow = shown.filter((h) => h.in_race_window);
  const first = inWindow.length ? hourLabel(inWindow[0].time) : null;
  const last = inWindow.length ? hourLabel(inWindow[inWindow.length - 1].time) : null;
  const top = Math.ceil((Math.max(heavyAirKt + 4, ...data.map((d) => d.gust)) + 2) / 5) * 5;
  const ticks = Array.from({ length: top / 5 + 1 }, (_, i) => i * 5);

  return (
    <figure>
      <div className="h-64 w-full sm:h-72">
        <ResponsiveContainer>
          <ComposedChart data={data} margin={{ top: 8, right: 8, bottom: 0, left: -16 }}>
            <CartesianGrid
              strokeDasharray="3 3"
              stroke="currentColor"
              strokeOpacity={0.12}
              vertical={false}
            />
            {first && last && (
              <ReferenceArea
                x1={first}
                x2={last}
                fill="#1b84b3"
                fillOpacity={0.08}
                ifOverflow="visible"
              />
            )}
            <XAxis
              dataKey="label"
              tick={{ fontSize: 12, fill: "currentColor" }}
              tickLine={false}
              axisLine={false}
              interval="preserveStartEnd"
            />
            <YAxis
              domain={[0, top]}
              ticks={ticks}
              tick={{ fontSize: 12, fill: "currentColor" }}
              tickLine={false}
              axisLine={false}
              unit=" kt"
              width={56}
            />
            <Tooltip
              contentStyle={{ borderRadius: 8, fontSize: 13 }}
              formatter={(v: number | number[], name: string) => [
                Array.isArray(v) ? `${v[0]}–${v[1]} kt` : `${Math.round(v)} kt`,
                names[name] ?? name,
              ]}
              labelFormatter={(l, p) => `${l}${p?.[0] ? ` · ${p[0].payload.dir}` : ""}`}
            />
            <Area
              type="monotone"
              dataKey="range"
              stroke="none"
              fill="#1b84b3"
              fillOpacity={0.18}
              isAnimationActive={false}
            />
            <Area
              type="monotone"
              dataKey="gust"
              stroke="#94a3b8"
              strokeDasharray="4 3"
              fill="#94a3b8"
              fillOpacity={0.08}
              isAnimationActive={false}
            />
            {showModels &&
              models.map((m) => (
                <Line
                  key={m.key}
                  type="monotone"
                  dataKey={m.key}
                  stroke={MODEL_COLOURS[m.key] ?? "#64748b"}
                  strokeWidth={1.25}
                  dot={false}
                  connectNulls
                  isAnimationActive={false}
                />
              ))}
            <Line
              type="monotone"
              dataKey="wind"
              stroke="#1b84b3"
              strokeWidth={2.5}
              dot={false}
              isAnimationActive={false}
            />
          </ComposedChart>
        </ResponsiveContainer>
      </div>
      <figcaption className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-xs text-slate-500 dark:text-slate-400">
        <span className="flex items-center gap-1.5">
          <span className="inline-block h-0.5 w-4 bg-sea-500" /> Consensus wind
        </span>
        <span className="flex items-center gap-1.5">
          <span className="inline-block h-3 w-4 rounded-sm bg-sea-500/30" /> Model range
        </span>
        <span className="flex items-center gap-1.5">
          <span className="inline-block h-0.5 w-4 border-t-2 border-dashed border-slate-400" />{" "}
          Gusts
        </span>
        <span className="flex items-center gap-1.5">
          <span className="inline-block h-3 w-4 rounded-sm bg-sea-500/10" /> Race window
        </span>
        {showModels &&
          models.map((m) => (
            <span key={m.key} className="flex items-center gap-1.5">
              <span
                className="inline-block h-0.5 w-4"
                style={{ background: MODEL_COLOURS[m.key] ?? "#64748b" }}
              />{" "}
              {m.name}
            </span>
          ))}
        {models.length > 1 && (
          <button
            type="button"
            onClick={() => setShowModels((v) => !v)}
            className="ml-auto font-medium text-sea-600 underline print:hidden dark:text-sea-100"
          >
            {showModels ? "Hide models" : "Show each model"}
          </button>
        )}
      </figcaption>
    </figure>
  );
}
