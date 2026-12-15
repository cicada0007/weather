# Haulcast

Weather-aware truck routing with React, Django, Leaflet, Valhalla, OSRM, and Open-Meteo. Haulcast compares up to three real driving routes using the weather forecast for the truck's estimated arrival at each checkpoint.

## What it does

- Geocodes origins and destinations with Nominatim.
- Requests a truck route and two alternates from Valhalla, with OSRM as an availability fallback. If the provider returns fewer, Haulcast shows only real alternatives.
- Samples each route every 10, 25, or 50 miles, including the origin and destination.
- Matches every checkpoint to the hourly forecast at its estimated arrival time.
- Classifies wind, rain, and snow as Low, Moderate, High, Severe, or No Travel, including the assessment's load-weight overrides.
- Aggregates segment exposure in miles and ranks routes by no-travel miles, severe miles, high miles, distance-weighted average risk, then travel time.
- Displays route geometry, checkpoint ETAs, conditions, risk drivers, and route summaries on a Leaflet map.
- Provides a route-specific weather heatmap for every hour from departure through departure +48 hours, with manual scrubbing and playback.
- Supports keyboard navigation, responsive layouts, reduced motion, request cancellation, and explicit loading, empty, stale, and error states.

## Architecture

```
frontend/   React 19, TypeScript, Vite, React Leaflet, native CSS
backend/    Django 4.2 JSON API, requests, threaded route processing
```

The browser talks only to the Django API. Django owns upstream requests, checkpoint sampling, unit conversion, weather-to-ETA matching, risk scoring, and route ranking. This keeps the safety-critical logic testable and consistent across clients.

No paid API key or database is required. The default public Valhalla, OSRM, and Nominatim services are suitable for development and this assessment, not high-volume production traffic. Follow their usage policies and move to a paid or self-hosted provider for a production launch.

## Run locally

Prerequisites: Node.js 20+ and Python 3.9+ (Python 3.12 recommended). On macOS, avoid the system LibreSSL Python 3.9 if it cannot establish TLS with the routing provider. A modern Python installed with `uv python install 3.12` works well.

### 1. Start Django

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py runserver 8000
```

Django listens on `http://localhost:8000`.

### 2. Start React

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. Vite proxies `/api` to Django. For a production-bundle smoke test, run `npm run build && npm run preview` and open `http://localhost:4173`; the preview server uses the same API proxy. The sample San Francisco to Sacramento trip is ready to analyze and normally returns three alternatives.

For a separate API origin:

```bash
cp .env.example .env.local
# Set VITE_API_BASE_URL, then restart Vite.
```

## Tests and checks

```bash
cd backend
source .venv/bin/activate
python manage.py test

cd ../frontend
npm test
npm run lint
npm run build
```

Backend tests mock all upstream HTTP. They cover threshold boundaries, load escalations, checkpoint spacing, ETA forecast matching, segment exposure, recommendation ordering, and request validation. Frontend tests cover route comparison rendering and the 0-48 hour forecast controls.

## API

### `GET /api/health/`

Returns `{"status":"ok"}`.

### `GET /api/geocode/?q=Sacramento`

Returns up to five `{label, lat, lng}` results.

### `POST /api/analyze/`

```json
{
  "origin": {"label": "San Francisco, CA", "lat": 37.7749, "lng": -122.4194},
  "destination": {"label": "Sacramento, CA", "lat": 38.5816, "lng": -121.4944},
  "departure_time": "2026-12-16T14:00:00Z",
  "load_weight": 32000,
  "sample_interval": 25
}
```

Returns `recommended_route_id` and route objects. Each route contains Leaflet-ready `[lat, lng]` geometry, distance, duration, checkpoints, and segment-mile risk summaries. Checkpoint weather contains wind mph, rain inches/hour, snow inches/hour, temperature Fahrenheit, ETA, overall risk, and risk drivers.

### `POST /api/heatmap/`

```json
{
  "geometry": [[39.0997, -94.5786], [39.7392, -104.9903]],
  "departure_time": "2026-12-16T14:00:00Z",
  "load_weight": 32000
}
```

Returns up to 30 corridor points and 49 hourly frames. The frame at offset `n` represents `departure_time + n hours`, not the current time.

## Risk and ranking details

Risk scores are Low 0, Moderate 1, High 2, Severe 3, and No Travel 4. Overall checkpoint risk is the maximum across wind, rain, and snow after load overrides. Segment risk conservatively uses the higher-risk endpoint. Average risk is distance-weighted across segments, not a simple checkpoint average.

Threshold ranges use inclusive lower bounds. Rain at exactly 1.00 in/hr is Severe and above 1.00 is No Travel. Snow at exactly 3.0 in/hr is Severe and above 3.0 is No Travel. Wind at exactly 55 mph is No Travel.

Open-Meteo reports snowfall in centimeters. The backend converts it to inches before scoring. Rain and showers are added for total rainfall. Forecast matching uses the latest hourly forecast at or before the checkpoint ETA.

## Deploy

### Django on Render

The included `render.yaml` defines the API service. Create a Render Blueprint from the repository, then set `CORS_ALLOWED_ORIGINS` to the exact frontend origin, for example `https://haulcast.vercel.app`. Update `ALLOWED_HOSTS` if the generated API hostname differs.

### React on Vercel

Import the repository in Vercel and set:

- Root directory: `frontend`
- Build command: `npm run build`
- Output directory: `dist`
- Environment variable: `VITE_API_BASE_URL=https://your-api.onrender.com/api`

Redeploy the frontend after changing the API URL. Do not put a trailing slash on `VITE_API_BASE_URL`.

## Walkthrough

`docs/WALKTHROUGH.md` contains a 7-minute recording plan mapped to the assessment rubric.

## Data and safety

Haulcast is a planning aid, not an operational control system. Public routing and forecast services can be delayed or unavailable. Drivers must follow official advisories, road closures, regulations, and company policy.
