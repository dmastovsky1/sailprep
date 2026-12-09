# Sailprep mobile

An Expo (React Native) app for race day on the water.

- **Plan a race:** venue search, boat and race window, the same as the web app.
- **Offline briefs:** saved briefs live in a JSON file on the phone and open with no signal.
- **Forecast-change alerts:** on launch and whenever the app comes back to the foreground, it
  re-fetches every saved brief. If the race window moved by 3 kt or more, or the direction by
  20° or more, it posts a local notification and marks the brief with what changed.

Briefs for past race days are dropped automatically. There is no sign-in.

## Run it

Start the API from the repo root (`docker compose up --build`, optionally with
`SAILPREP_DEMO_FORECAST=true`), then:

```bash
cd apps/mobile
npm install
EXPO_PUBLIC_API_URL=http://<your-laptop-LAN-ip>:8000 npx expo start
```

Scan the QR code with Expo Go. The phone has to reach the API, so use your laptop's LAN address
rather than `localhost`.

## Checks

```bash
npm run typecheck
npm test          # pure logic in src/lib: change detection, saved-brief store, refresh
npm run format:check
```

Alerts are local notifications raised when the app checks; server-sent push (so alerts arrive
with the app closed) needs an Expo push account and is left for later.
