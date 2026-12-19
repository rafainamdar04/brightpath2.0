import { useMemo } from 'react';
import { coverage, gaps, Model } from '../engine';
import { actions, go, useStore } from '../lib/store';
import { Empty, Meter, pct } from '../ui';

export function Dashboard({ model }: { model: Model }) {
  const st = useStore();
  const have = useMemo(() => new Set(st.skills), [st.skills]);
  if (!st.tracked.length) return (
    <div className="page"><h1>Progress</h1>
      <Empty title="You are not tracking any careers yet"><p>Open a match and press Track. You can follow several careers at once.</p><button className="btn primary" onClick={() => go('matches')}>See my matches</button></Empty>
    </div>
  );
  return (
    <div className="page">
      <div className="page-head"><div><h1>Progress</h1><p className="sub">Tick learn, build and certify steps on each career's plan. Built evidence counts toward your stack match.</p></div></div>
      <div className="grid cols-3">
        {st.tracked.map(t => {
          const role = model.roleById[t.roleId]; if (!role) return null;
          // skills you have built proof for count as yours
          const built = Object.entries(t.done).filter(([, d]) => d.build).map(([k]) => k);
          const withBuilt = new Set([...have, ...built]);
          const plan = gaps(model, t.roleId, have, 10);
          const steps = plan.reduce((a, g) => a + 2 + (g.id in t.done && t.done[g.id].cert !== undefined ? 1 : 0), 0);
          const ticked = plan.reduce((a, g) => a + (t.done[g.id]?.learn ? 1 : 0) + (t.done[g.id]?.build ? 1 : 0) + (t.done[g.id]?.cert ? 1 : 0), 0);
          const next = plan.find(g => !t.done[g.id]?.build);
          const c0 = coverage(model, t.roleId, have), c1 = coverage(model, t.roleId, withBuilt);
          return (
            <article key={t.roleId} className="card">
              <div className="card-head"><button className="textbtn" onClick={() => go('role/' + t.roleId)}><b>{role.title}</b><span className="small muted">tracking since {new Date(t.added).toLocaleDateString()}</span></button>
                <button className="icon-btn" title="Stop tracking" onClick={() => actions.untrack(t.roleId)}>×</button></div>
              <Meter value={c1} ghost={undefined} label="Stack match with built projects" right={pct(c1)} proven />
              <Meter value={steps ? ticked / steps : 0} label="Plan steps done" right={`${ticked}/${steps}`} />
              <dl className="facts">
                <div><dt>Match from resume</dt><dd className="num">{pct(c0)}</dd></div>
                <div><dt>Skills with built proof</dt><dd className="num">{built.length}</dd></div>
              </dl>
              {next ? <div className="next"><span className="small muted">Next:</span> {t.done[next.id]?.learn ? 'build a project with' : 'learn'} <b>{model.byId[next.id].name}</b></div> : <div className="next">Plan complete. Time to apply.</div>}
            </article>
          );
        })}
      </div>
    </div>
  );
}
