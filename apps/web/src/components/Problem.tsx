import Link from "next/link";

import { ApiError } from "@/lib/api";

export function Problem({ title, detail }: { title: string; detail: string }) {
  return (
    <div className="mx-auto max-w-xl rounded-2xl border border-slate-200 bg-white p-6 dark:border-slate-800 dark:bg-slate-900">
      <h1 className="text-xl font-semibold">{title}</h1>
      <p className="mt-2 text-slate-600 dark:text-slate-400">{detail}</p>
      <Link href="/" className="mt-4 inline-block font-medium text-sea-600 underline">
        Plan another brief
      </Link>
    </div>
  );
}

/** The right message for a failed brief: the API's reason for bad input, a retry hint otherwise. */
export function BriefProblem({ error }: { error: unknown }) {
  if (error instanceof ApiError && error.status < 500) {
    return <Problem title="We couldn't build that brief" detail={error.message} />;
  }
  return (
    <Problem
      title="The forecast is unavailable right now"
      detail="The forecast provider didn't respond. Try again in a minute."
    />
  );
}
