import type { Metadata } from "next";

import { BriefView } from "@/components/BriefView";
import { BriefProblem, Problem } from "@/components/Problem";
import { getBrief } from "@/lib/api";
import { longDate, parseBriefQuery } from "@/lib/format";

type SearchParams = Promise<Record<string, string | string[] | undefined>>;

export async function generateMetadata({
  searchParams,
}: {
  searchParams: SearchParams;
}): Promise<Metadata> {
  const q = parseBriefQuery(await searchParams);
  return { title: q ? `${q.venue}, ${longDate(q.date)}` : "Race brief" };
}

export default async function BriefPage({ searchParams }: { searchParams: SearchParams }) {
  const q = parseBriefQuery(await searchParams);
  if (!q) {
    return (
      <Problem
        title="That link is missing something"
        detail="A brief needs a venue, a boat and a date."
      />
    );
  }
  try {
    const brief = await getBrief(q);
    return <BriefView brief={brief} />;
  } catch (e) {
    return <BriefProblem error={e} />;
  }
}
