import type { Route } from './types';

export const sampleRoute: Route = {
  id: 'route-1', name: 'Route 1', distance_miles: 601.2, duration_seconds: 32400,
  geometry: [[39, -94], [39.7, -104]], recommended: true,
  summary: { low_miles: 500, moderate_miles: 70, high_miles: 20, severe_miles: 11.2, no_travel_miles: 0, average_risk: 0.7 },
  checkpoints: [{
    id: 'cp-0', distance_miles: 0, location: [39, -94], eta: '2026-12-15T15:00:00Z',
    weather: { wind_mph: 18, rain_in_hr: 0, snow_in_hr: 0, temperature_f: 42 },
    risk: { level: 'Low', score: 0, drivers: [] },
  }],
};
