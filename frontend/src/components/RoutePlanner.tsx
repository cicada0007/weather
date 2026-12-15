import { ArrowsDownUp, ArrowRight, CalendarBlank, Package } from '@phosphor-icons/react';
import LocationInput from './LocationInput';
import type { Location } from '../types';

interface Props {
  origin: Location | null;
  destination: Location | null;
  departure: string;
  loadWeight: number;
  interval: 10 | 25 | 50;
  loading: boolean;
  error: string | null;
  onOrigin: (value: Location | null) => void;
  onDestination: (value: Location | null) => void;
  onDeparture: (value: string) => void;
  onLoadWeight: (value: number) => void;
  onInterval: (value: 10 | 25 | 50) => void;
  onSubmit: () => void;
}

export default function RoutePlanner(props: Props) {
  const {
    origin, destination, departure, loadWeight, interval, loading, error,
    onOrigin, onDestination, onDeparture, onLoadWeight, onInterval, onSubmit,
  } = props;

  function swapLocations() {
    onOrigin(destination);
    onDestination(origin);
  }

  return (
    <form className="planner" onSubmit={(event) => { event.preventDefault(); onSubmit(); }}>
      <div className="panel-heading">
        <div>
          <h1>Plan a safer haul</h1>
          <p>Compare weather at your arrival time, not just departure.</p>
        </div>
      </div>

      <div className="location-stack">
        <LocationInput id="origin" label="Origin" value={origin} onChange={onOrigin} placeholder="City, state, or address" />
        <button className="swap-button" type="button" onClick={swapLocations} aria-label="Swap origin and destination" title="Swap locations">
          <ArrowsDownUp size={17} weight="bold" />
        </button>
        <LocationInput id="destination" label="Destination" value={destination} onChange={onDestination} placeholder="City, state, or address" />
      </div>

      <div className="field">
        <label htmlFor="departure">Departure date and time</label>
        <div className="input-with-icon">
          <CalendarBlank size={18} aria-hidden="true" />
          <input id="departure" type="datetime-local" value={departure} onChange={(event) => onDeparture(event.target.value)} required />
        </div>
        <small>Forecasts are available up to 15 days ahead.</small>
      </div>

      <div className="field">
        <label htmlFor="load-weight">Load weight</label>
        <div className="input-with-icon weight-input">
          <Package size={18} aria-hidden="true" />
          <input id="load-weight" type="number" min="0" max="80000" step="500" value={loadWeight} onChange={(event) => onLoadWeight(Number(event.target.value))} required />
          <span>lb</span>
        </div>
        <small>Weight changes wind risk at 30,000 and 40,000 lb.</small>
      </div>

      <fieldset className="field interval-field">
        <legend>Weather checkpoint spacing</legend>
        <div className="segmented-control">
          {([10, 25, 50] as const).map((value) => (
            <label key={value} className={interval === value ? 'selected' : ''}>
              <input type="radio" name="interval" value={value} checked={interval === value} onChange={() => onInterval(value)} />
              {value} mi
            </label>
          ))}
        </div>
      </fieldset>

      {error && <div className="form-error" role="alert">{error}</div>}

      <button className="primary-button analyze-button" type="submit" disabled={loading || !origin || !destination || !departure}>
        <span>{loading ? 'Analyzing corridor weather' : 'Analyze routes'}</span>
        {!loading && <ArrowRight size={19} weight="bold" />}
        {loading && <span className="button-loader" aria-hidden="true" />}
      </button>
    </form>
  );
}
