# Sailprep

[![CI](https://github.com/dmastovsky1/sailprep/actions/workflows/ci.yml/badge.svg)](https://github.com/dmastovsky1/sailprep/actions/workflows/ci.yml)

A sailing forecaster for racers. Pick a venue, a boat and a race window, and Sailprep builds a race-day weather brief: wind, gusts and direction across several forecast models, tides, local conditions notes, and gentle time-stamped heads-ups such as *"At 2 pm the breeze is forecast at 20+ kt, so you might want to start thinking about depowering."* Briefs can be shared as a PDF straight into a crew group chat.

After sailing, you can log what you actually saw. Sailprep compares those logs (plus nearby buoys and weather stations) with what was forecast, and learns a correction for venues you sail often.

Sailprep is a forecaster, not a coach: it describes the weather and never gives tactical advice.

Built first for inshore racing in dinghies, foilers and keelboats, plus offshore passages and a phone app.

<p>
  <img src="docs/screenshots/brief-desktop.png" alt="Race brief for a J/70 at Newport: conditions, heads-ups, wind chart and hour by hour" width="68%">
  <img src="docs/screenshots/brief-phone.png" alt="The same brief on a phone in dark mode" width="28%">
</p>

<sub>Screenshots use recorded forecast data.</sub>

## Repository layout

```
packages/core/   Python package: forecast fetching, analysis, heads-ups, brief rendering (working today)
apps/api/        FastAPI backend and scheduled worker
apps/web/        Next.js web app
apps/mobile/     Expo (React Native) app with offline briefs
docs/            Architecture and design notes
```

## Try it today

The core package already works as a command-line tool:

```bash
cd packages/core
pip install -e ".[dev]"
sailprep boats
sailprep brief --venue "Newport" --boat j70 --date 2026-07-18 --start 11:00 --end 16:00
```

Sample output: [`packages/core/examples/newport-j70.md`](packages/core/examples/newport-j70.md).

## Run it

```bash
docker compose up --build
```

Then open http://localhost:3000 for the web app, or http://localhost:8000/docs for the API. This starts PostgreSQL, runs the database migrations, and starts the API, the forecast worker and the web app.

No internet, or just want to look around? `SAILPREP_DEMO_FORECAST=true docker compose up --build` serves a recorded Newport forecast for any place and date, labelled "Demo data" on every brief. See [apps/web](apps/web/README.md) and [apps/api](apps/api/README.md).

Phone app: see [apps/mobile](apps/mobile/README.md).

## Architecture

See [docs/architecture.md](docs/architecture.md) for the system design and [ROADMAP.md](ROADMAP.md) for the build plan.

## Development

Every pull request runs lint (ruff), strict type checks (mypy) and tests (pytest, Python 3.11 to 3.13) in GitHub Actions. Jobs only run for the parts of the repo a change touches.

## Disclaimer

Sailprep is a planning aid. Always check official marine forecasts and follow race committee instructions.

## License

MIT
