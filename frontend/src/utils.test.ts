import { describe, expect, it } from 'vitest';
import { formatDistance, formatDuration, formatForecastTime, riskLabel } from './utils';

describe('display formatting', () => {
  it('formats route duration without losing half hours', () => {
    expect(formatDuration(32400)).toBe('9h 00m');
    expect(formatDuration(1800)).toBe('30 min');
  });
  it('rounds display mileage and maps risk scores', () => {
    expect(formatDistance(601.6)).toBe('602 mi');
    expect([0, 1, 2, 3, 4].map(riskLabel)).toEqual(['Low', 'Moderate', 'High', 'Severe', 'No Travel']);
  });
  it('anchors the forecast slider to departure rather than current time', () => {
    const start = '2026-12-15T00:00:00Z';
    const expected = new Intl.DateTimeFormat(undefined, { weekday: 'short', month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' }).format(new Date('2026-12-17T00:00:00Z'));
    expect(formatForecastTime(start, 48)).toBe(expected);
  });
});
