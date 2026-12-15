import type { RiskLevel } from './types';

export const RISK_COLORS: Record<RiskLevel, string> = {
  Low: '#2b7a62',
  Moderate: '#c28a22',
  High: '#dc6b32',
  Severe: '#c83f3f',
  'No Travel': '#662f3c',
};

export function formatDuration(seconds: number) {
  const hours = Math.floor(seconds / 3600);
  const minutes = Math.round((seconds % 3600) / 60);
  if (!hours) return `${minutes} min`;
  return `${hours}h ${minutes.toString().padStart(2, '0')}m`;
}

export function formatDistance(miles: number) {
  return `${Math.round(miles).toLocaleString()} mi`;
}

export function formatEta(value: string) {
  return new Intl.DateTimeFormat(undefined, {
    weekday: 'short',
    hour: 'numeric',
    minute: '2-digit',
  }).format(new Date(value));
}

export function formatForecastTime(departure: string, offset: number) {
  const date = new Date(new Date(departure).getTime() + offset * 3_600_000);
  return new Intl.DateTimeFormat(undefined, {
    weekday: 'short',
    month: 'short',
    day: 'numeric',
    hour: 'numeric',
    minute: '2-digit',
  }).format(date);
}

export function riskLabel(score: number) {
  if (score >= 4) return 'No Travel';
  if (score >= 3) return 'Severe';
  if (score >= 2) return 'High';
  if (score >= 1) return 'Moderate';
  return 'Low';
}

export function localDateTimeValue(date: Date) {
  const local = new Date(date.getTime() - date.getTimezoneOffset() * 60_000);
  return local.toISOString().slice(0, 16);
}

export function defaultDeparture() {
  const date = new Date();
  date.setMinutes(0, 0, 0);
  date.setHours(date.getHours() + 1);
  return localDateTimeValue(date);
}
