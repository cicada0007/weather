import { fireEvent, render, screen } from '@testing-library/react';
import { useState } from 'react';
import { describe, expect, it } from 'vitest';
import LocationInput from './LocationInput';
import type { Location } from '../types';

function Harness() {
  const [location, setLocation] = useState<Location | null>({ label: 'San Francisco, California', lat: 37.7749, lng: -122.4194 });
  return <LocationInput id="origin" label="Origin" value={location} onChange={setLocation} placeholder="City" />;
}

describe('LocationInput', () => {
  it('keeps the typed query when clearing a previous selection', () => {
    render(<Harness />);
    const input = screen.getByRole('combobox', { name: 'Origin' });
    fireEvent.change(input, { target: { value: 'Oakland, California' } });
    expect(input).toHaveValue('Oakland, California');
    expect(screen.getByRole('button', { name: 'Search origin' })).toBeEnabled();
    expect(screen.getByText('Enter a place, then press Enter to search.')).toBeInTheDocument();
  });
});
