import { useEffect, useRef, useState } from 'react';
import { BookOpenText, CloudSun, CloudCheck, MapTrifold, TruckTrailer, WarningOctagon } from '@phosphor-icons/react';
import { analyzeTrip, getHeatmap } from './api';
import CheckpointPanel from './components/CheckpointPanel';
import ForecastControl from './components/ForecastControl';
import RiskGuide from './components/RiskGuide';
import RouteList from './components/RouteList';
import RouteMap from './components/RouteMap';
import RoutePlanner from './components/RoutePlanner';
import type { Analysis, Checkpoint, Heatmap, Location, TripRequest } from './types';
import { defaultDeparture, formatDistance, formatDuration, localDateTimeValue, RISK_COLORS } from './utils';

const DEMO_ORIGIN: Location = { label: 'San Francisco, California, United States', lat: 37.7749, lng: -122.4194 };
const DEMO_DESTINATION: Location = { label: 'Sacramento, California, United States', lat: 38.5816, lng: -121.4944 };

function RouteSkeletons() {
  return <div className="route-skeletons" aria-label="Loading route comparisons">{[0, 1, 2].map((item) => <div className="route-skeleton" key={item}><span /><strong /><span /><span /></div>)}</div>;
}

export default function App() {
  const [origin, setOrigin] = useState<Location | null>(DEMO_ORIGIN);
  const [destination, setDestination] = useState<Location | null>(DEMO_DESTINATION);
  const [departure, setDeparture] = useState(defaultDeparture());
  const [loadWeight, setLoadWeight] = useState(32000);
  const [interval, setInterval] = useState<10 | 25 | 50>(25);
  const [analysis, setAnalysis] = useState<Analysis | null>(null);
  const [submittedTrip, setSubmittedTrip] = useState<TripRequest | null>(null);
  const [selectedId, setSelectedId] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [mode, setMode] = useState<'routes' | 'heatmap'>('routes');
  const [heatmap, setHeatmap] = useState<Heatmap | null>(null);
  const [heatLoading, setHeatLoading] = useState(false);
  const [heatError, setHeatError] = useState<string | null>(null);
  const [forecastOffset, setForecastOffset] = useState(0);
  const [focusedCheckpoint, setFocusedCheckpoint] = useState<Checkpoint | null>(null);
  const [guideOpen, setGuideOpen] = useState(false);
  const analysisRequest = useRef<AbortController | null>(null);

  const selectedRoute = analysis?.routes.find((route) => route.id === selectedId) ?? null;
  const dirty = Boolean(analysis && submittedTrip && (
    origin?.label !== submittedTrip.origin.label || destination?.label !== submittedTrip.destination.label ||
    loadWeight !== submittedTrip.load_weight || interval !== submittedTrip.sample_interval ||
    departure !== localDateTimeValue(new Date(submittedTrip.departure_time))
  ));

  useEffect(() => () => analysisRequest.current?.abort(), []);

  useEffect(() => {
    if (!selectedRoute || !submittedTrip) return;
    const controller = new AbortController();
    setHeatLoading(true);
    setHeatError(null);
    setHeatmap(null);
    setForecastOffset(0);
    getHeatmap(selectedRoute.geometry, submittedTrip.departure_time, submittedTrip.load_weight, controller.signal)
      .then(setHeatmap)
      .catch((reason: Error) => {
        if (reason.name !== 'AbortError') setHeatError(reason.message || 'Forecast heatmap could not be loaded.');
      })
      .finally(() => { if (!controller.signal.aborted) setHeatLoading(false); });
    return () => controller.abort();
  }, [selectedRoute, submittedTrip]);

  async function runAnalysis() {
    if (!origin || !destination || !departure) {
      setError('Select an origin and destination from the search results.');
      return;
    }
    if (!Number.isFinite(Date.parse(departure))) {
      setError('Choose a valid departure date and time.');
      return;
    }
    if (!Number.isFinite(loadWeight) || loadWeight < 0 || loadWeight > 80000) {
      setError('Load weight must be between 0 and 80,000 lb.');
      return;
    }
    analysisRequest.current?.abort();
    const controller = new AbortController();
    analysisRequest.current = controller;
    const trip: TripRequest = {
      origin, destination, departure_time: new Date(departure).toISOString(),
      load_weight: loadWeight, sample_interval: interval,
    };
    setLoading(true);
    setError(null);
    try {
      const result = await analyzeTrip(trip, controller.signal);
      setAnalysis(result);
      setSubmittedTrip(trip);
      setSelectedId(result.recommended_route_id);
      setFocusedCheckpoint(null);
      setMode('routes');
    } catch (reason) {
      if (reason instanceof Error && reason.name === 'AbortError') return;
      setError(reason instanceof Error ? reason.message : 'Route analysis failed. Please try again.');
    } finally {
      if (!controller.signal.aborted) setLoading(false);
    }
  }

  function selectRoute(id: string) {
    setSelectedId(id);
    setFocusedCheckpoint(null);
  }

  return (
    <div className="app-shell">
      <header className="app-header">
        <a className="brand" href="/" aria-label="Haulcast home">
          <span className="brand-mark"><TruckTrailer size={25} weight="bold" /></span>
          <span>haulcast<span className="brand-dot">.</span></span>
          <small>WEATHER ROUTING</small>
        </a>
        <div className="header-actions">
          <span className="data-status"><CloudCheck size={17} weight="fill" /> Live forecast data</span>
          <button type="button" className="guide-button" onClick={() => setGuideOpen(true)}><BookOpenText size={18} /> Risk guide</button>
        </div>
      </header>

      <main className="workspace">
        <aside className="sidebar">
          <RoutePlanner
            origin={origin} destination={destination} departure={departure} loadWeight={loadWeight} interval={interval}
            loading={loading} error={error} onOrigin={setOrigin} onDestination={setDestination} onDeparture={setDeparture}
            onLoadWeight={setLoadWeight} onInterval={setInterval} onSubmit={runAnalysis}
          />
          {loading && !analysis && <RouteSkeletons />}
          {analysis && (
            <>
              {dirty && <div className="stale-notice">Trip details changed. Analyze again to refresh these results.</div>}
              <RouteList routes={analysis.routes} selectedId={selectedId} onSelect={selectRoute} />
            </>
          )}
          {!analysis && !loading && (
            <div className="sidebar-note">
              <span>01</span><p><b>Three routes, compared fairly.</b> Every option uses the same departure, load, and checkpoint spacing.</p>
            </div>
          )}
        </aside>

        <section className="map-workspace" aria-label="Route and weather map">
          <div className="map-toolbar">
            <div className="map-route-title">
              <span>{selectedRoute ? selectedRoute.name : 'Corridor overview'}</span>
              <strong>{selectedRoute ? `${formatDuration(selectedRoute.duration_seconds)} · ${formatDistance(selectedRoute.distance_miles)}` : 'Your safest route, at a glance'}</strong>
            </div>
            <div className="map-mode-switch" role="group" aria-label="Map display mode">
              <button type="button" className={mode === 'routes' ? 'active' : ''} onClick={() => setMode('routes')} aria-pressed={mode === 'routes'}><MapTrifold size={17} /> Routes</button>
              <button type="button" className={mode === 'heatmap' ? 'active' : ''} onClick={() => setMode('heatmap')} aria-pressed={mode === 'heatmap'} disabled={!selectedRoute}><CloudSun size={17} /> Weather heatmap</button>
            </div>
          </div>

          {selectedRoute && selectedRoute.summary.no_travel_miles > 0 && mode === 'routes' && (
            <div className="travel-warning"><WarningOctagon size={19} weight="fill" /><span><b>No-travel conditions on {Math.round(selectedRoute.summary.no_travel_miles)} miles.</b> Compare another route or adjust departure.</span></div>
          )}

          <div className="map-canvas-wrap">
            <RouteMap
              analysis={analysis} selectedRoute={selectedRoute} mode={mode} heatmap={heatmap} forecastOffset={forecastOffset}
              focusedCheckpoint={focusedCheckpoint} onSelectRoute={selectRoute}
            />
            {!analysis && !loading && (
              <div className="map-empty-state">
                <span className="empty-icon"><MapTrifold size={28} weight="bold" /></span>
                <h2>Weather along every mile.</h2>
                <p>Analyze the sample trip or enter your own to see routes, arrival-time risk, and a 48-hour corridor forecast.</p>
              </div>
            )}
            {loading && <div className="map-loading"><span className="loading-line" /><b>Building your weather-aware routes</b><span>Routing, sampling checkpoints, and matching hourly forecasts</span></div>}
            {mode === 'heatmap' && heatLoading && <div className="heatmap-status">Loading 49 forecast hours along the corridor...</div>}
            {mode === 'heatmap' && heatError && <div className="heatmap-error" role="alert">{heatError}</div>}
            {analysis && (
              <div className="risk-legend" role="group" aria-label="Weather risk legend">
                {Object.entries(RISK_COLORS).map(([level, color]) => <span key={level}><i style={{ background: color }} />{level}</span>)}
              </div>
            )}
            <div className="map-attribution-note">Routes: Valhalla / OSRM · Forecasts: Open-Meteo</div>
          </div>

          {mode === 'heatmap' && selectedRoute && submittedTrip && (
            <ForecastControl heatmap={heatmap} departure={submittedTrip.departure_time} offset={forecastOffset} loading={heatLoading} onOffset={setForecastOffset} />
          )}
          {selectedRoute && mode === 'routes' && <CheckpointPanel route={selectedRoute} onFocus={setFocusedCheckpoint} />}
        </section>
      </main>
      <RiskGuide open={guideOpen} onClose={() => setGuideOpen(false)} />
    </div>
  );
}
