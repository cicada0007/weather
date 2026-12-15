import { Pause, Play } from '@phosphor-icons/react';
import { useEffect, useState } from 'react';
import type { Heatmap } from '../types';
import { formatForecastTime } from '../utils';

interface Props {
  heatmap: Heatmap | null;
  departure: string;
  offset: number;
  loading: boolean;
  onOffset: (offset: number) => void;
}

export default function ForecastControl({ heatmap, departure, offset, loading, onOffset }: Props) {
  const [playing, setPlaying] = useState(false);

  useEffect(() => {
    if (!playing || !heatmap) return;
    const timer = window.setInterval(() => onOffset((offset + 1) % 49), 650);
    return () => window.clearInterval(timer);
  }, [playing, heatmap, offset, onOffset]);

  useEffect(() => setPlaying(false), [heatmap]);

  return (
    <div className="forecast-control">
      <button
        type="button"
        className="play-button"
        onClick={() => setPlaying((value) => !value)}
        disabled={!heatmap || loading}
        aria-label={playing ? 'Pause forecast' : 'Play forecast'}
      >
        {playing ? <Pause size={18} weight="fill" /> : <Play size={18} weight="fill" />}
      </button>
      <div className="forecast-track">
        <div className="forecast-labels">
          <label htmlFor="forecast-hour">Forecast hour <b>+{offset}h</b></label>
          <span>{formatForecastTime(departure, offset)}</span>
        </div>
        <input
          id="forecast-hour"
          type="range"
          min="0"
          max="48"
          step="1"
          value={offset}
          disabled={!heatmap || loading}
          onChange={(event) => { setPlaying(false); onOffset(Number(event.target.value)); }}
          style={{ '--forecast-progress': `${(offset / 48) * 100}%` } as React.CSSProperties}
        />
        <div className="forecast-ticks" aria-hidden="true"><span>0h</span><span>12h</span><span>24h</span><span>36h</span><span>48h</span></div>
      </div>
    </div>
  );
}
