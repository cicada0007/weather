import { ArrowRight, Check, Clock, RoadHorizon, WarningOctagon } from '@phosphor-icons/react';
import type { Route } from '../types';
import { formatDistance, formatDuration, riskLabel } from '../utils';

interface Props {
  routes: Route[];
  selectedId: string;
  onSelect: (id: string) => void;
}

export default function RouteList({ routes, selectedId, onSelect }: Props) {
  return (
    <section className="route-results" aria-labelledby="route-options-heading">
      <div className="results-heading">
        <h2 id="route-options-heading">Route options</h2>
        <span>{routes.length} found</span>
      </div>
      <div className="route-list">
        {routes.map((route) => {
          const selected = route.id === selectedId;
          const criticalMiles = route.summary.no_travel_miles + route.summary.severe_miles;
          return (
            <button
              type="button"
              key={route.id}
              className={`route-card ${selected ? 'selected' : ''}`}
              onClick={() => onSelect(route.id)}
              aria-pressed={selected}
            >
              <div className="route-card-topline">
                <span className="route-name">{route.name}</span>
                {route.recommended ? (
                  <span className="recommended-badge"><Check size={13} weight="bold" /> Recommended</span>
                ) : (
                  <span className="route-select-label">Compare <ArrowRight size={13} /></span>
                )}
              </div>
              <div className="route-primary-metrics">
                <strong>{formatDuration(route.duration_seconds)}</strong>
                <span>{formatDistance(route.distance_miles)}</span>
              </div>
              <div className="route-risk-row">
                <span className={criticalMiles > 0 ? 'risk-warning' : 'risk-clear'}>
                  {criticalMiles > 0 ? <WarningOctagon size={15} weight="fill" /> : <RoadHorizon size={15} />}
                  {criticalMiles > 0 ? `${Math.round(criticalMiles)} critical mi` : 'No critical miles'}
                </span>
                <span>{Math.round(route.summary.high_miles)} high mi</span>
              </div>
              <div className="route-card-footer">
                <span>Average risk <b>{riskLabel(route.summary.average_risk)}</b></span>
                <span><Clock size={13} /> ETA-based</span>
              </div>
            </button>
          );
        })}
      </div>
    </section>
  );
}
