"use client";

import { useEffect, useState } from "react";

import { sailorFetch } from "@/lib/sailor";
import type { Me, Venue } from "@/lib/types";

const EMPTY: Me = { boat: null, venues: [] };

/** The boat and recent venues remembered for this device, plus ways to update them. */
export function useMe() {
  const [me, setMe] = useState<Me>(EMPTY);

  useEffect(() => {
    sailorFetch("/api/v1/me")
      .then((r) => (r.ok ? r.json() : EMPTY))
      .then(setMe)
      .catch(() => {});
  }, []);

  /** Remember this boat and venue; failures are ignored since it's only a convenience. */
  function remember(boat: string, venue: Venue) {
    sailorFetch("/api/v1/me/boat", { method: "PUT", body: JSON.stringify({ boat }) }).catch(
      () => {},
    );
    sailorFetch("/api/v1/me/venues", { method: "POST", body: JSON.stringify(venue) }).catch(
      () => {},
    );
  }

  return { me, remember };
}
