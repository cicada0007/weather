import type { Analysis, Heatmap, Location, TripRequest } from './types';

const API_BASE = (import.meta.env.VITE_API_BASE_URL ?? '/api').replace(/\/$/, '');

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers: { 'Content-Type': 'application/json', ...options?.headers },
  });
  const body = await response.json().catch(() => null);
  if (!response.ok) {
    const detail = body?.detail ?? body?.error ?? body?.message;
    const validation = body?.errors
      ? Object.values(body.errors).flat().join(' ')
      : null;
    throw new Error(detail ?? validation ?? `Request failed (${response.status}).`);
  }
  return body as T;
}

export function geocode(query: string, signal?: AbortSignal) {
  return request<{ results: Location[] }>(`/geocode/?q=${encodeURIComponent(query)}`, { signal });
}

export function analyzeTrip(trip: TripRequest, signal?: AbortSignal) {
  return request<Analysis>('/analyze/', {
    method: 'POST',
    body: JSON.stringify(trip),
    signal,
  });
}

export function getHeatmap(
  geometry: [number, number][],
  departureTime: string,
  loadWeight: number,
  signal?: AbortSignal,
) {
  return request<Heatmap>('/heatmap/', {
    method: 'POST',
    body: JSON.stringify({ geometry, departure_time: departureTime, load_weight: loadWeight }),
    signal,
  });
}
