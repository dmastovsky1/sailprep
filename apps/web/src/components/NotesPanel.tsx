"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";

import { sailorFetch } from "@/lib/sailor";
import type { Note, Venue } from "@/lib/types";

const field =
  "w-full rounded-lg border border-slate-300 bg-white px-3 py-2 shadow-sm outline-none focus:border-sea-500 focus:ring-2 focus:ring-sea-500/30 dark:border-slate-700 dark:bg-slate-900";

function byline(n: Note): string {
  if (!n.shared) return "Private note, only you see it";
  return n.author ? `Shared by ${n.author}` : "Shared anonymously";
}

/** Local knowledge for the venue: shared notes from other sailors and your private ones. */
export function NotesPanel({ venue, notes }: { venue: Venue; notes: Note[] }) {
  const router = useRouter();
  const [open, setOpen] = useState(false);
  const [body, setBody] = useState("");
  const [shared, setShared] = useState(false);
  const [name, setName] = useState("");
  const [status, setStatus] = useState<"idle" | "saving" | "error">("idle");

  async function save(e: React.FormEvent) {
    e.preventDefault();
    setStatus("saving");
    const res = await sailorFetch("/api/v1/notes", {
      method: "POST",
      body: JSON.stringify({ venue, body, shared, author_name: shared ? name || null : null }),
    }).catch(() => null);
    if (!res?.ok) return setStatus("error");
    setStatus("idle");
    setBody("");
    setOpen(false);
    router.refresh();
  }

  async function remove(id: number) {
    await sailorFetch(`/api/v1/notes/${id}`, { method: "DELETE" }).catch(() => {});
    router.refresh();
  }

  return (
    <div>
      {notes.length ? (
        <ul className="space-y-2">
          {notes.map((n) => (
            <li
              key={n.id}
              className="rounded-xl border border-slate-200 bg-white p-3 text-sm dark:border-slate-800 dark:bg-slate-900"
            >
              <p className="leading-relaxed">{n.body}</p>
              <p className="mt-1 flex justify-between text-xs text-slate-500 dark:text-slate-400">
                {byline(n)}
                {n.mine && (
                  <button
                    type="button"
                    onClick={() => remove(n.id)}
                    className="underline hover:text-red-600 print:hidden"
                  >
                    Delete
                  </button>
                )}
              </p>
            </li>
          ))}
        </ul>
      ) : (
        <p className="text-sm text-slate-600 dark:text-slate-400">No notes for this venue yet.</p>
      )}

      {open ? (
        <form
          onSubmit={save}
          className="mt-3 space-y-3 rounded-xl border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900 print:hidden"
        >
          <textarea
            required
            minLength={3}
            maxLength={2000}
            rows={3}
            value={body}
            onChange={(e) => setBody(e.target.value)}
            aria-label="Your note"
            placeholder="What should a visitor know about the conditions here? e.g. the sea breeze usually fills from the south by 1 pm."
            className={field}
          />
          <label className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              checked={shared}
              onChange={(e) => setShared(e.target.checked)}
              className="h-4 w-4 accent-sea-600"
            />
            Share with sailors at this venue
          </label>
          {shared && (
            <input
              value={name}
              onChange={(e) => setName(e.target.value)}
              maxLength={60}
              aria-label="Name to show (optional)"
              placeholder="Name to show (leave blank to stay anonymous)"
              className={field}
            />
          )}
          {status === "error" && (
            <p role="alert" className="text-sm text-red-600">
              Couldn&apos;t save the note. Try again in a minute.
            </p>
          )}
          <div className="flex gap-2">
            <button
              type="submit"
              disabled={status === "saving"}
              className="rounded-lg bg-sea-600 px-4 py-2 text-sm font-semibold text-white hover:bg-sea-700 disabled:opacity-60"
            >
              Save note
            </button>
            <button type="button" onClick={() => setOpen(false)} className="px-3 text-sm">
              Cancel
            </button>
          </div>
        </form>
      ) : (
        <button
          type="button"
          onClick={() => setOpen(true)}
          className="mt-3 text-sm font-medium text-sea-600 underline print:hidden dark:text-sea-100"
        >
          Add a note
        </button>
      )}
    </div>
  );
}
