import { File, Paths } from "expo-file-system";

import { parse } from "./store";
import type { SavedBrief } from "./types";

// One JSON file in the app's documents folder; small enough to rewrite on every change.
const file = () => new File(Paths.document, "saved-briefs.json");

export async function load(): Promise<SavedBrief[]> {
  const f = file();
  return f.exists ? parse(await f.text()) : [];
}

export async function save(list: SavedBrief[]): Promise<void> {
  const f = file();
  if (!f.exists) f.create();
  await f.write(JSON.stringify(list));
}
