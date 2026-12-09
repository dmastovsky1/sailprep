"use client";

import "maplibre-gl/dist/maplibre-gl.css";

import { useEffect, useRef } from "react";

import type { PassageSample, Waypoint } from "@/lib/types";

import { OSM_STYLE } from "./VenueMap";

/** The planned route with the forecast points along it. */
export function RouteMap({ route, samples }: { route: Waypoint[]; samples: PassageSample[] }) {
  const el = useRef<HTMLDivElement>(null);

  useEffect(() => {
    let map: import("maplibre-gl").Map | undefined;
    let cancelled = false;
    import("maplibre-gl").then(({ Map, LngLatBounds, NavigationControl }) => {
      if (cancelled || !el.current || !route.length) return;
      const bounds = new LngLatBounds();
      route.forEach((w) => bounds.extend([w.longitude, w.latitude]));
      map = new Map({
        container: el.current,
        style: OSM_STYLE,
        bounds,
        fitBoundsOptions: { padding: 40 },
      });
      map.addControl(new NavigationControl({ showCompass: false }), "top-right");
      map.on("load", () => {
        map!.addSource("route", {
          type: "geojson",
          data: {
            type: "Feature",
            properties: {},
            geometry: {
              type: "LineString",
              coordinates: samples.map((s) => [s.longitude, s.latitude]),
            },
          },
        });
        map!.addLayer({
          id: "route",
          type: "line",
          source: "route",
          paint: { "line-color": "#1b84b3", "line-width": 3 },
        });
        map!.addSource("points", {
          type: "geojson",
          data: {
            type: "FeatureCollection",
            features: samples.map((s) => ({
              type: "Feature",
              properties: {},
              geometry: { type: "Point", coordinates: [s.longitude, s.latitude] },
            })),
          },
        });
        map!.addLayer({
          id: "points",
          type: "circle",
          source: "points",
          paint: {
            "circle-radius": 3,
            "circle-color": "#ffffff",
            "circle-stroke-color": "#1b84b3",
            "circle-stroke-width": 2,
          },
        });
      });
    });
    return () => {
      cancelled = true;
      map?.remove();
    };
  }, [route, samples]);

  return (
    <div
      ref={el}
      role="img"
      aria-label="Map of the planned route"
      className="h-72 w-full overflow-hidden rounded-xl border border-slate-200 dark:border-slate-800"
    />
  );
}
