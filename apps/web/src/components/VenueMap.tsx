"use client";

import "maplibre-gl/dist/maplibre-gl.css";

import { useEffect, useRef } from "react";

import type { Venue } from "@/lib/types";

// OpenStreetMap raster tiles: free and keyless, fine for a light-traffic prototype.
export const OSM_STYLE = {
  version: 8 as const,
  sources: {
    osm: {
      type: "raster" as const,
      tiles: ["https://tile.openstreetmap.org/{z}/{x}/{y}.png"],
      tileSize: 256,
      attribution: "© OpenStreetMap contributors",
    },
  },
  layers: [{ id: "osm", type: "raster" as const, source: "osm" }],
};

/** Where the forecast is for, so sailors can check it is their race area. */
export function VenueMap({ venue }: { venue: Venue }) {
  const el = useRef<HTMLDivElement>(null);

  useEffect(() => {
    let map: import("maplibre-gl").Map | undefined;
    let cancelled = false;
    import("maplibre-gl").then(({ Map, Marker, NavigationControl }) => {
      if (cancelled || !el.current) return;
      const center: [number, number] = [venue.longitude, venue.latitude];
      map = new Map({ container: el.current, style: OSM_STYLE, center, zoom: 11 });
      map.addControl(new NavigationControl({ showCompass: false }), "top-right");
      new Marker({ color: "#1b84b3" }).setLngLat(center).addTo(map);
    });
    return () => {
      cancelled = true;
      map?.remove();
    };
  }, [venue.latitude, venue.longitude]);

  return (
    <div
      ref={el}
      role="img"
      aria-label={`Map of ${venue.name}`}
      className="h-56 w-full overflow-hidden rounded-xl border border-slate-200 sm:h-64 dark:border-slate-800"
    />
  );
}
