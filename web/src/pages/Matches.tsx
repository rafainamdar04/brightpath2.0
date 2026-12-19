import { useMemo, useState } from 'react';
import { Model, NOT_GOAL, rank, whatIf } from '../engine';
import { actions, go, useStore } from '../lib/store';
import { Empty, Meter, pct } from '../ui';

export function Matches({ model }: { model: Model }) {
  const st = useStore();
  const have = useMemo(() => new Set(st.skills), [st.skills]);
  const ms = useMemo(() => rank(model, have), [model, have]);
  const [family, setFamily] = useState('All');
  const [add, setAdd] = useState('');
  const fams = ['All', ...Array.from(new Set(model.roles.map(r => r.family)))];
  const wi = useMemo(() => (add ? whatIf(model, have, add) : null), [add, have, model]);
  const tracked = new Set(st.tracked.map(t => t.roleId));

  if (!st.skills.length) return <div className="page"><h1>Career matches</h1><Empty title="No skills yet"><p>Upload a resume or pick skills first.</p><button className="btn primary" onClick={() => go('')}>Assess my skills</button></Empty></div>;
  const top = ms[0];
  const candidates = model.skills.filter(s => !have.has(s.id) && !NOT_GOAL.has(s.id)).sort((a, b) => b.share - a.share).slice(0, 80);

  return (
    <div className="page">
      <div className="page-head">
        <div>
          <h1>Your career matches</h1>
          <p className="sub">Ranked from {st.skills.length} skills. <b>Stack match</b> is how much of a role's usual tools you already use. <b>Role fit</b> is the model's estimate of how strongly your stack points to that role, with the head start that common roles get taken out.</p>
        </div>
        <button className="btn" onClick={() => go('review')}>Edit skills</button>
      </div>

      <div className="callout next-up">
        <span className="small muted">Closest fit</span><b>{top.role.title}</b>
        <span className="small">You already use {top.shared.length} of the tools common in this role{top.pct !== null && top.pct >= 10 ? `, which puts your stack ahead of about ${top.pct}% of ${model.bench[top.role.id]?.early ? 'early-career ' : ''}people in it` : ''}.</span>
      </div>

      <div className="seg" role="tablist">{fams.map(f => <button key={f} className={f === family ? 'on' : ''} onClick={() => setFamily(f)}>{f}</button>)}</div>

      <ol className="career-list">
        {ms.filter(m => family === 'All' || m.role.family === family).slice(0, family === 'All' ? 12 : 50).map((m, i) => (
          <li key={m.role.id} className="crow">
            <span className="rank num">{i + 1}</span>
            <div className="grow">
              <button className="textbtn" onClick={() => go('role/' + m.role.id)}><b>{m.role.title}</b></button>
              <span className="why">
                {m.shared.length ? <>You use {m.shared.slice(0, 3).map(s => `${model.byId[s.id].name} (${pct(s.p)} of them do)`).join(', ')}.</> : <>Little overlap so far.</>}
                {m.missingCore.length > 0 && <> Most common gap: {model.byId[m.missingCore[0].id].name}, used by {pct(m.missingCore[0].p)}.</>}
              </span>
            </div>
            <div className="fitcol" style={{ minWidth: 170 }}>
              <Meter value={m.cov} label="Stack match" right={pct(m.cov)} />
              <span className="small muted num">Role fit: {pct(m.prob)} · n={m.role.n.toLocaleString()}</span>
            </div>
            <button className="btn sm" onClick={() => { actions.track(m.role.id); }} disabled={tracked.has(m.role.id)}>{tracked.has(m.role.id) ? 'Tracking' : 'Track'}</button>
          </li>
        ))}
      </ol>

      <section className="panel">
        <div className="panel-head"><h2>What if you learned one more skill?</h2></div>
        <div className="whatif-row">
          <div className="field"><label className="field-label" htmlFor="wi">Add a skill</label>
            <select id="wi" value={add} onChange={e => setAdd(e.target.value)}>
              <option value="">Choose a skill…</option>
              {candidates.map(s => <option key={s.id} value={s.id}>{s.name}</option>)}
            </select></div>
          {add && <p className="small muted" style={{ flex: 2 }}>Matches recomputed with {model.byId[add].name} added. Arrows show how far each role moves in your ranking.</p>}
        </div>
        {wi && (
          <div className="rows mt">
            {wi.map(w => (
              <div key={w.role.id} className="row">
                <div className="grow"><b>{w.role.title}</b></div>
                <span className="num small muted">{pct(w.covBefore)} → <b style={{ color: 'var(--ink)' }}>{pct(w.cov)}</b></span>
                <span className={'num w44 ' + (w.move > 0 ? 'gain' : '')}>{w.move > 0 ? `▲${w.move}` : w.move < 0 ? `▼${-w.move}` : '·'}</span>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
