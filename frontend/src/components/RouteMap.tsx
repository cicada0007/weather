import { useEffect, useMemo } from 'react';
import { CircleMarker, MapContainer, Polyline, Popup, TileLayer, useMap } from 'react-leaflet';
import L from 'leaflet';
import { CloudRain, Snowflake, Wind } from '@phosphor-icons/react';
import type { Analysis, Checkpoint, Heatmap, Route } from '../types';
import { formatDistance, formatEta, RISK_COLORS } from '../utils';

interface Props {
  analysis: Analysis | null;
  selectedRoute: Route | null;
  mode: 'routes' | 'heatmap';
  heatmap: Heatmap | null;
  forecastOffset: number;
  focusedCheckpoint: Checkpoint | null;
  onSelectRoute: (id: string) => void;
}

function MapController({ routes, boundsKey, focused }: { routes: Route[]; boundsKey: string; focused: Checkpoint | null }) {
  const map = useMap();
  useEffect(() => {
    const points = routes.flatMap((route) => route.geometry);
    if (points.length) map.fitBounds(L.latLngBounds(points), { padding: [42, 42], maxZoom: 10 });
  }, [map, boundsKey, routes]);
  useEffect(() => {
    if (focused) map.flyTo(focused.location, Math.max(map.getZoom(), 8), { duration: 0.65 });
  }, [map, focused]);
  return null;
}

function nearestIndices(route: Route, heatmap: Heatmap) {
  return heatmap.points.map((point) => {
    let nearest = 0;
    let distance = Infinity;
    route.geometry.forEach(([lat, lng], index) => {
      const next = (lat - point.lat) ** 2 + (lng - point.lng) ** 2;
      if (next < distance) { nearest = index; distance = next; }
    });
    return nearest;
  });
}

function HeatSegments({ route, heatmap, offset }: { route: Route; heatmap: Heatmap; offset: number }) {
  const indices = useMemo(() => nearestIndices(route, heatmap), [route, heatmap]);
  const frame = heatmap.frames[offset];
  if (!frame) return null;
  return (
    <>
      {indices.slice(0, -1).map((start, index) => {
        const end = indices[index + 1];
        if (end <= start) return null;
        const score = Math.max(frame.risks[index]?.score ?? 0, frame.risks[index + 1]?.score ?? 0);
        const level = score >= 4 ? 'No Travel' : score >= 3 ? 'Severe' : score >= 2 ? 'High' : score >= 1 ? 'Moderate' : 'Low';
        return (
          <Polyline
            key={index}
            positions={route.geometry.slice(start, end + 1)}
            pathOptions={{ color: RISK_COLORS[level], weight: 8, opacity: 0.9, lineCap: 'round', lineJoin: 'round' }}
          />
        );
      })}
    </>
  );
}

export default function RouteMap({ analysis, selectedRoute, mode, heatmap, forecastOffset, focusedCheckpoint, onSelectRoute }: Props) {
  const routes = analysis?.routes ?? [];
  return (
    <MapContainer center={[39.5, -98.35]} zoom={4} preferCanvas className="route-map" zoomControl={true} scrollWheelZoom={true}>
      <TileLayer
        attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> &copy; <a href="https://carto.com/attributions">CARTO</a>'
        url="https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png"
        subdomains="abcd"
        maxZoom={19}
      />
      <MapController routes={routes} boundsKey={analysis?.recommended_route_id ?? 'empty'} focused={focusedCheckpoint} />
      {routes.map((route) => {
        const selected = route.id === selectedRoute?.id;
        return (
          <Polyline
            key={route.id}
            positions={route.geometry}
            eventHandlers={{ click: () => onSelectRoute(route.id) }}
            pathOptions={{
              color: selected ? '#236352' : '#89958f',
              weight: selected ? 6 : 4,
              opacity: mode === 'heatmap' ? (selected ? 0.18 : 0.08) : (selected ? 0.95 : 0.48),
              lineCap: 'round',
            }}
          />
        );
      })}
      {mode === 'heatmap' && selectedRoute && heatmap && <HeatSegments route={selectedRoute} heatmap={heatmap} offset={forecastOffset} />}
      {mode === 'routes' && selectedRoute?.checkpoints.map((checkpoint) => (
        <CircleMarker
          key={checkpoint.id}
          center={checkpoint.location}
          radius={6}
          pathOptions={{ color: '#ffffff', weight: 2, fillColor: RISK_COLORS[checkpoint.risk.level], fillOpacity: 1 }}
        >
          <Popup className="weather-popup">
            <div className="popup-content">
              <span className="popup-mile">{formatDistance(checkpoint.distance_miles)} from origin</span>
              <strong>{formatEta(checkpoint.eta)}</strong>
              <span className="popup-risk" style={{ color: RISK_COLORS[checkpoint.risk.level] }}>{checkpoint.risk.level} risk</span>
              <div className="popup-weather-grid">
                <span><Wind size={15} /> Wind <b>{Math.round(checkpoint.weather.wind_mph)} mph</b></span>
                <span><CloudRain size={15} /> Rain <b>{checkpoint.weather.rain_in_hr.toFixed(2)} in/hr</b></span>
                <span><Snowflake size={15} /> Snow <b>{checkpoint.weather.snow_in_hr.toFixed(2)} in/hr</b></span>
              </div>
              {checkpoint.risk.drivers.length > 0 && <p>{checkpoint.risk.drivers.join(' · ')}</p>}
            </div>
          </Popup>
        </CircleMarker>
      ))}
    </MapContainer>
  );
}
