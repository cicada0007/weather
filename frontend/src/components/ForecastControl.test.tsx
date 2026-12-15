import { fireEvent, render, screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import ForecastControl from './ForecastControl';

const heatmap = {
  points: [{ lat: 39, lng: -94, distance_miles: 0 }],
  frames: Array.from({ length: 49 }, (_, offset_hours) => ({ offset_hours, risks: [{ level: 'Low' as const, score: 0, wind_mph: 10, rain_in_hr: 0, snow_in_hr: 0 }] })),
};

describe('ForecastControl', () => {
  it('supports the full 0 to 48 hour range', () => {
    const onOffset = vi.fn();
    render(<ForecastControl heatmap={heatmap} departure="2026-12-15T00:00:00Z" offset={0} loading={false} onOffset={onOffset} />);
    const slider = screen.getByRole('slider');
    expect(slider).toHaveAttribute('max', '48');
    fireEvent.change(slider, { target: { value: '48' } });
    expect(onOffset).toHaveBeenCalledWith(48);
  });
  it('disables playback until forecast data is ready', () => {
    render(<ForecastControl heatmap={null} departure="2026-12-15T00:00:00Z" offset={0} loading={true} onOffset={() => {}} />);
    expect(screen.getByRole('button', { name: 'Play forecast' })).toBeDisabled();
    expect(screen.getByRole('slider')).toBeDisabled();
  });
});
