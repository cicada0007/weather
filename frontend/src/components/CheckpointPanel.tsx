import type { CSSProperties } from 'react';
import { CloudRain, Snowflake, Wind } from '@phosphor-icons/react';
import type { Checkpoint, Route } from '../types';
import { formatEta, RISK_COLORS } from '../utils';

interface Props {
  route: Route;
  onFocus: (checkpoint: Checkpoint) => void;
}

export default function CheckpointPanel({ route, onFocus }: Props) {
  return (
    <section className="checkpoint-panel" aria-labelledby="checkpoint-heading">
      <div className="checkpoint-heading">
        <div>
          <h2 id="checkpoint-heading">Trip checkpoints</h2>
          <p>{route.name} · Select a checkpoint to inspect its position</p>
        </div>
        <span>{route.checkpoints.length} stops</span>
      </div>
      <div className="checkpoint-scroll">
        {route.checkpoints.map((checkpoint, index) => (
          <button
            type="button"
            className="checkpoint-card"
            key={checkpoint.id}
            onClick={() => onFocus(checkpoint)}
            style={{ '--risk-color': RISK_COLORS[checkpoint.risk.level] } as CSSProperties}
          >
            <span className="checkpoint-topline">
              <span>{index === 0 ? 'Origin' : index === route.checkpoints.length - 1 ? 'Destination' : `Mile ${Math.round(checkpoint.distance_miles)}`}</span>
              <span className="checkpoint-risk">{checkpoint.risk.level}</span>
            </span>
            <strong>{formatEta(checkpoint.eta)}</strong>
            <span className="checkpoint-weather">
              <span><Wind size={14} /> {Math.round(checkpoint.weather.wind_mph)} mph</span>
              <span><CloudRain size={14} /> {checkpoint.weather.rain_in_hr.toFixed(2)} in</span>
              {checkpoint.weather.snow_in_hr > 0 && <span><Snowflake size={14} /> {checkpoint.weather.snow_in_hr.toFixed(2)} in</span>}
            </span>
          </button>
        ))}
      </div>
    </section>
  );
}
