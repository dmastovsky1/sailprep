# Roadmap

Each phase ships as a series of small pull requests with green CI. A phase is done when its gate is met.

## Phase 0: Foundation
- [x] Prototype: Open-Meteo forecast, boat profiles, timed heads-ups, Markdown brief
- [x] Monorepo layout with the prototype as `packages/core`
- [x] CI: ruff, mypy (strict), pytest with coverage on Python 3.11 to 3.13, path-filtered jobs
- [x] Dependabot for Python and GitHub Actions

**Gate:** CI green on `main`.

## Phase 1: API and database
- [x] FastAPI service, health check, Docker Compose with PostgreSQL
- [x] Tables and Alembic migrations for venues, saved briefs, forecast runs and points
- [x] Worker pulling GFS, ECMWF, ICON and HRRR from Open-Meteo on a schedule
- [x] Briefs carry per-model values, a consensus and the spread between models
- [x] Briefs without an account (`POST /api/v1/briefs`, short links at `/b/{id}`), integration tests on Postgres in CI

**Gate:** a brief is served by the API with integration tests passing.

## Phase 2: Web app v1
- [x] Brief API endpoints (live from Open-Meteo, stateless share links)
- [x] Plan a race, brief page with wind chart
- [x] Model spread and venue map
- [x] PDF export and share links (native share sheet for group chats)
- [ ] Preview deploys on every PR; production deploy on merge

**Gate:** a live URL anyone can use.

## Phase 3: Logging and learning
- [x] Saved boat and venues without sign-in (a random key on the device); real accounts later
- [x] End-of-day observation log, private by default with a share switch
- [x] Hourly NOAA buoy and coastal station records
- [x] Per-venue bias correction, shown beside the raw forecast

**Gate:** corrections reduce forecast error at a test venue. Met in simulation (`test_corrections_reduce_error_at_a_venue_with_a_sea_breeze`); a real venue needs a season of logs.

## Phase 4: Richer forecasts and local knowledge
- [x] Tides (NOAA CO-OPS), waves and currents (Open-Meteo Marine)
- [x] Accuracy-weighted model blend per venue
- [ ] Venue knowledge pipeline with cited notes (needs a Claude API key; not started)
- [x] Sailor notes, private by default with a share switch (only shared notes go in PDFs)

**Gate:** briefs show tides, waves and model confidence.

## Phase 5: Mobile and offshore
- [x] Expo app with offline briefs and forecast-change alerts (store builds and push from the server come later)
- [x] Offshore mode: multi-day forecasts along a route of waypoints, summarised by watch
