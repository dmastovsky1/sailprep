import type { Metadata } from "next";

import { BriefView } from "@/components/BriefView";
import { BriefProblem } from "@/components/Problem";
import { getSavedBrief } from "@/lib/api";
import { longDate } from "@/lib/format";

type Params = Promise<{ id: string }>;

export async function generateMetadata({ params }: { params: Params }): Promise<Metadata> {
  try {
    const brief = await getSavedBrief((await params).id);
    return { title: `${brief.venue.name}, ${longDate(brief.date)}` };
  } catch {
    return { title: "Race brief" };
  }
}

/** A saved brief behind a short link: /b/{id}. */
export default async function SavedBriefPage({ params }: { params: Params }) {
  try {
    return <BriefView brief={await getSavedBrief((await params).id)} />;
  } catch (e) {
    return <BriefProblem error={e} />;
  }
}
