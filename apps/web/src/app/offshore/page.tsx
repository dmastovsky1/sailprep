import type { Metadata } from "next";

import { OffshorePlanner } from "@/components/OffshorePlanner";
import { getBoatClasses } from "@/lib/api";

export const metadata: Metadata = { title: "Offshore passage" };
export const dynamic = "force-dynamic";

export default async function OffshorePage() {
  const boats = await getBoatClasses();
  return (
    <div className="mx-auto max-w-3xl">
      <h1 className="text-3xl font-bold tracking-tight">Offshore passage forecast</h1>
      <p className="mt-3 text-slate-600 dark:text-slate-400">
        Enter your route, departure and expected average speed. Sailprep works out where you should
        be every few hours and shows the forecast for that place and time, by watch. It forecasts
        your plan; it does not route you.
      </p>
      <div className="mt-8">
        <OffshorePlanner boats={boats} />
      </div>
    </div>
  );
}
