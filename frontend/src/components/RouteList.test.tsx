import { fireEvent, render, screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import RouteList from './RouteList';
import { sampleRoute } from '../test-fixtures';

describe('RouteList', () => {
  it('surfaces recommendation and exposure metrics', () => {
    render(<RouteList routes={[sampleRoute]} selectedId="route-1" onSelect={() => {}} />);
    expect(screen.getByText('Recommended')).toBeInTheDocument();
    expect(screen.getByText('9h 00m')).toBeInTheDocument();
    expect(screen.getByText('11 critical mi')).toBeInTheDocument();
    expect(screen.getByRole('button')).toHaveAttribute('aria-pressed', 'true');
  });
  it('selects a compared route', () => {
    const onSelect = vi.fn();
    render(<RouteList routes={[{ ...sampleRoute, recommended: false }]} selectedId="" onSelect={onSelect} />);
    fireEvent.click(screen.getByRole('button'));
    expect(onSelect).toHaveBeenCalledWith('route-1');
  });
});
