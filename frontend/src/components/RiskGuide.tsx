import { X } from '@phosphor-icons/react';
import { useEffect, useRef } from 'react';

interface Props { open: boolean; onClose: () => void; }

const rows = [
  ['Wind', '< 25 mph', '25-34 mph', '35-44 mph', '45-54 mph', '≥ 55 mph'],
  ['Rain', '< 0.10 in/hr', '0.10-0.25', '0.25-0.50', '0.50-1.00', '> 1.00 in/hr'],
  ['Snow', '< 0.5 in/hr', '0.5-1.0', '1.0-2.0', '2.0-3.0', '> 3.0 in/hr'],
];

export default function RiskGuide({ open, onClose }: Props) {
  const dialog = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    if (open && !dialog.current?.open) dialog.current?.showModal();
    if (!open && dialog.current?.open) dialog.current.close();
  }, [open]);

  return (
    <dialog ref={dialog} className="risk-dialog" onCancel={onClose} onClick={(event) => { if (event.target === event.currentTarget) onClose(); }}>
      <div className="dialog-content">
        <div className="dialog-heading">
          <div><h2>Weather risk guide</h2><p>Each checkpoint uses the highest risk across wind, rain, and snow.</p></div>
          <button type="button" className="icon-button" onClick={onClose} aria-label="Close risk guide"><X size={20} /></button>
        </div>
        <div className="risk-table-wrap" tabIndex={0} role="region" aria-label="Risk thresholds">
          <table className="risk-table">
            <thead><tr><th>Condition</th><th>Low</th><th>Moderate</th><th>High</th><th>Severe</th><th>No Travel</th></tr></thead>
            <tbody>{rows.map((row) => <tr key={row[0]}>{row.map((cell, index) => index === 0 ? <th key={cell} scope="row">{cell}</th> : <td key={cell}>{cell}</td>)}</tr>)}</tbody>
          </table>
        </div>
        <div className="load-rules">
          <h3>Load-aware escalations</h3>
          <ul>
            <li>Any load: wind at or above 55 mph means No Travel.</li>
            <li>Above 30,000 lb: 45-54 mph wind means No Travel.</li>
            <li>Above 40,000 lb: 35-44 mph wind means Severe.</li>
          </ul>
        </div>
        <div className="ranking-rules">
          <h3>Recommendation order</h3>
          <p>No-travel miles, severe miles, high miles, distance-weighted average risk, then travel time. Segment risk conservatively uses the higher of its two endpoint risks.</p>
        </div>
      </div>
    </dialog>
  );
}
