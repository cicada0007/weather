export type RiskLevel = 'Low' | 'Moderate' | 'High' | 'Severe' | 'No Travel';

export interface Location {
  label: string;
  lat: number;
  lng: number;
}

export interface Weather {
  wind_mph: number;
  rain_in_hr: number;
  snow_in_hr: number;
  temperature_f: number;
}

export interface Risk {
  level: RiskLevel;
  score: number;
  drivers: string[];
}

export interface Checkpoint {
  id: string;
  distance_miles: number;
  location: [number, number];
  eta: string;
  weather: Weather;
  risk: Risk;
}

export interface RouteSummary {
  low_miles: number;
  moderate_miles: number;
  high_miles: number;
  severe_miles: number;
  no_travel_miles: number;
  average_risk: number;
}

export interface Route {
  id: string;
  name: string;
  distance_miles: number;
  duration_seconds: number;
  geometry: [number, number][];
  checkpoints: Checkpoint[];
  summary: RouteSummary;
  recommended: boolean;
}

export interface Analysis {
  recommended_route_id: string;
  routes: Route[];
}

export interface TripRequest {
  origin: Location;
  destination: Location;
  departure_time: string;
  load_weight: number;
  sample_interval: 10 | 25 | 50;
}

export interface HeatPoint {
  lat: number;
  lng: number;
  distance_miles: number;
}

export interface HeatRisk {
  level: RiskLevel;
  score: number;
  wind_mph: number;
  rain_in_hr: number;
  snow_in_hr: number;
}

export interface HeatFrame {
  offset_hours: number;
  risks: HeatRisk[];
}

export interface Heatmap {
  points: HeatPoint[];
  frames: HeatFrame[];
}
