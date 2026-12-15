# Haulcast Loom walkthrough (about 7 minutes)

Record at 1440x900 or larger with the browser console closed. Use the San Francisco to Sacramento sample trip, 32,000 lb, and 25-mile checkpoints. Have a second trip ready in case a public API is slow.

## 0:00-0:35 - Product and stack

- State the problem: a route can look clear at departure but be dangerous when the truck actually arrives.
- Show the React planner and live Leaflet map.
- Mention Django, Valhalla truck routing, OSRM fallback, Nominatim, and Open-Meteo. No paid API keys are needed.

## 0:35-1:45 - Trip analysis

- Edit the origin or destination and select a geocoded result.
- Set departure, load weight, and 25-mile spacing.
- Select Analyze routes.
- Explain that the backend requests real OSRM alternatives and batches hourly weather requests.

## 1:45-3:00 - Routes and checkpoints

- Compare route cards: travel time, mileage, critical miles, high-risk miles, and average risk.
- Select different routes on the card and directly on the map.
- Select map checkpoints and checkpoint cards. Show ETA, wind, rain, snow, risk, and risk drivers.
- Explain that forecasts match estimated arrival time, not departure time.

## 3:00-4:00 - Risk and recommendation logic

- Open Risk guide and summarize the threshold table and load rules.
- Explain conservative segment classification and distance-weighted average risk.
- State recommendation order: no-travel miles, severe miles, high miles, average risk, travel time.
- In code, open the risk and recommendation modules and their boundary tests.

## 4:00-5:10 - Forecast heatmap

- Select Weather heatmap.
- Scrub from 0 to 48 hours. Emphasize that every frame is relative to the chosen departure.
- Play and pause the forecast.
- Explain that the heatmap samples the selected route corridor and reuses batched hourly forecast data.

## 5:10-6:00 - Load-aware behavior and resilience

- Change load from 32,000 lb to above 40,000 lb and rerun if a route has 35-44 mph wind. Otherwise demonstrate the corresponding unit test.
- Show the stale-result notice before rerunning.
- Mention request cancellation, upstream timeouts, API validation, responsive layout, and reduced-motion support.

## 6:00-7:00 - Code quality and close

- Show the separation between Django safety logic and React display components.
- Show the backend test run and frontend test, lint, and production build results.
- Explain that fewer than three routes are shown if the routing provider supplies fewer; the app never invents alternatives.
- Close with local setup and deployment documentation in README.md.
