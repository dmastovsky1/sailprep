import type { Metadata } from "next";

import { LogForm } from "@/components/LogForm";

export const metadata: Metadata = { title: "Log a day" };

export default function LogPage() {
  return (
    <div className="mx-auto max-w-xl">
      <h1 className="text-3xl font-bold tracking-tight">Log a day on the water</h1>
      <p className="mt-3 text-slate-600 dark:text-slate-400">
        Note what the wind actually did. Sailprep compares it with what was forecast, and once a
        venue has a few days of logs and buoy readings, briefs there are corrected for its local
        quirks. No account needed: your log stays on this device&apos;s key.
      </p>
      <div className="mt-8">
        <LogForm />
      </div>
    </div>
  );
}
