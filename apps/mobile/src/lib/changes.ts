import type { Brief } from "./types";

/** Changes smaller than these are normal run-to-run noise and not worth a notification. */
export const SPEED_STEP_KT = 3;
export const DIRECTION_STEP_DEG = 20;

function turn(from: number, to: number): number {
  return ((to - from + 540) % 360) - 180;
}

/**
 * A plain sentence on how the race window forecast moved between two briefs, or null when it
 * did not move enough to matter. It describes the forecast; it never says what to do about it.
 */
export function briefChange(before: Brief, after: Brief): string | null {
  const a = before.conditions;
  const b = after.conditions;
  const parts: string[] = [];
  const speed = b.wind_mean_kt - a.wind_mean_kt;
  if (Math.abs(speed) >= SPEED_STEP_KT) {
    parts.push(
      `wind now ${Math.round(b.wind_min_kt)}–${Math.round(b.wind_max_kt)} kt ` +
        `(was ${Math.round(a.wind_min_kt)}–${Math.round(a.wind_max_kt)})`,
    );
  }
  const gusts = b.gust_max_kt - a.gust_max_kt;
  if (Math.abs(gusts) >= SPEED_STEP_KT && Math.abs(speed) < SPEED_STEP_KT) {
    parts.push(`gusts now to ${Math.round(b.gust_max_kt)} kt (was ${Math.round(a.gust_max_kt)})`);
  }
  const shift = turn(a.direction_mean_deg, b.direction_mean_deg);
  if (Math.abs(shift) >= DIRECTION_STEP_DEG) {
    const way = shift > 0 ? "veered" : "backed";
    parts.push(`direction ${way} ${Math.round(Math.abs(shift))}° to ${b.direction_label}`);
  }
  if (parts.length === 0) return null;
  const text = parts.join(", ");
  return `${after.venue.name} ${after.date}: ${text}.`;
}
