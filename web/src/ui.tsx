import { ReactNode } from 'react';

const PATHS: Record<string, ReactNode> = {
  scan: <><path d="M4 7V5a1 1 0 0 1 1-1h2M17 4h2a1 1 0 0 1 1 1v2M20 17v2a1 1 0 0 1-1 1h-2M7 20H5a1 1 0 0 1-1-1v-2" /><path d="M8 9h8M8 12h8M8 15h5" /></>,
  rank: <><path d="M4 20V10M10 20V4M16 20v-7M22 20H2" /></>,
  check: <><rect x="4" y="4" width="16" height="16" rx="2" /><path d="M8 12l3 3 5-6" /></>,
  brief: <><rect x="3" y="7" width="18" height="13" rx="2" /><path d="M9 7V5a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2M3 13h18" /></>,
  flask: <><path d="M9 3h6M10 3v6L4.5 18.5A1.5 1.5 0 0 0 5.8 21h12.4a1.5 1.5 0 0 0 1.3-2.5L14 9V3" /><path d="M7 15h10" /></>,
  up: <path d="M12 19V5M6 11l6-6 6 6" />,
  file: <><path d="M14 3H6a1 1 0 0 0-1 1v16a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1V8z" /><path d="M14 3v5h5" /></>,
  ext: <><path d="M14 4h6v6M20 4l-9 9" /><path d="M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5" /></>,
  plus: <path d="M12 5v14M5 12h14" />,
  x: <path d="M6 6l12 12M18 6L6 18" />,
  pin: <><path d="M12 21s-7-6.2-7-12a7 7 0 0 1 14 0c0 5.8-7 12-7 12z" /><circle cx="12" cy="9" r="2.5" /></>,
};
export function Icon({ name, size = 18 }: { name: string; size?: number }) {
  return <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">{PATHS[name]}</svg>;
}

export function Meter({ value, label, right, big, ghost, proven }: { value: number; label?: ReactNode; right?: ReactNode; big?: boolean; ghost?: number; proven?: boolean }) {
  const v = Math.max(0, Math.min(1, value));
  return (
    <div className={'meter' + (big ? ' big' : '')}>
      {(label || right) && <div className="meter-top"><span>{label}</span><b className="num">{right}</b></div>}
      <div className="meter-bar" role="meter" aria-valuemin={0} aria-valuemax={100} aria-valuenow={Math.round(v * 100)}>
        <div className={'fill' + (proven ? ' proven' : '')} style={{ width: `${v * 100}%` }} />
        {ghost !== undefined && ghost > v && <div className="ghost" style={{ left: `${v * 100}%`, width: `${(Math.min(1, ghost) - v) * 100}%` }} />}
      </div>
    </div>
  );
}

export function Check({ on, onChange, children, disabled }: { on: boolean; onChange: () => void; children: ReactNode; disabled?: boolean }) {
  return (
    <label className={'check' + (on ? ' on' : '')}>
      <input type="checkbox" checked={on} onChange={onChange} disabled={disabled} />
      <span className="box"><svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3.5"><path d="M5 12l5 5 9-10" /></svg></span>
      <span>{children}</span>
    </label>
  );
}

export const pct = (x: number) => `${Math.round(x * 100)}%`;
export function Empty({ title, children }: { title: string; children?: ReactNode }) {
  return <div className="empty"><b>{title}</b>{children}</div>;
}
