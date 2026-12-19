import { useMemo, useState } from 'react';
import { coverage, gaps, Gap, Model, percentile, Role } from '../engine';
import { actions, go, Steps, useStore } from '../lib/store';
import { buildBrief, certsFor, learnLinks, projectsFor } from '../lib/content';
import { Check, Empty, Icon, Meter, pct } from '../ui';

export function coachBrief(model: Model, role: Role, have: Set<string>, plan: Gap[]) {
  const cov = coverage(model, role.id, have);
  const p = percentile(model, role.id, cov);
  const early = model.bench[role.id]?.early;
  const core = role.profile.filter(x => x.tier === 'core');
  const coreHave = core.filter(x => have.has(x.id));
  const nextThree = plan.slice(0, 3);
  const who = `${early ? 'early-career ' : ''}people in the role`;
  const stand = `Your stack covers ${pct(cov)} of the tools people in this role usually use` +
    (p === null ? '.' : p >= 10 ? `, more than about ${p}% of ${who}.` : `, which is below most ${who}. That is normal when you are starting out.`) +
    (core.length ? ` You have ${coreHave.length} of the ${core.length} tools that over half of them use.` : '');
  const gain = nextThree.reduce((a, g) => a + g.gain, 0);
  const move = nextThree.length ? `Learn ${nextThree.map(g => model.byId[g.id].name).join(', then ')}. Together they would lift your stack match by about ${Math.round(gain * 100)} points.` : 'You already use the tools this role relies on most. Spend the time on a strong project instead.';
  const weeks = nextThree.map((g, i) => ({ w: i + 1, title: model.byId[g.id].name, text: `Learn the basics, then use ${model.byId[g.id].name} in your portfolio project.` }));
  weeks.push({ w: weeks.length + 1, title: 'Ship and show', text: 'Finish one project that uses these together, write the README, and add it to your resume.' });
  return { stand, move, weeks };
}

export function RolePage({ model, roleId }: { model: Model; roleId: string }) {
  const st = useStore();
  const role = model.roleById[roleId];
  const have = useMemo(() => new Set(st.skills), [st.skills]);
  const [view, setView] = useState<'all' | 'early'>('all');
  const plan = useMemo(() => (role ? gaps(model, roleId, have, 10) : []), [model, roleId, have, role]);
  if (!role) return <Empty title="Role not found"><button className="btn" onClick={() => go('matches')}>Back to matches</button></Empty>;
  const tracked = st.tracked.find(t => t.roleId === roleId);
  const cov = coverage(model, roleId, have);
  const coach = coachBrief(model, role, have, plan);
  const canEarly = role.n_early >= 30;
  const prof = role.profile.filter(p => p.p >= 0.05);
  const val = (p: typeof prof[0]) => (view === 'early' && p.pe !== null ? p.pe : p.p);
  const tiers: [string, string][] = [['core', 'Used by most (50%+)'], ['common', 'Common (25–50%)'], ['distinctive', 'Sets the role apart (2x+ more than average)']];
  const projects = projectsFor(roleId, plan.map(g => g.id)).slice(0, 3);
  const done = (s: string): Steps => tracked?.done[s] || {};

  return (
    <div className="page">
      <a className="link back" href="#/matches">← Career matches</a>
      <div className="ws-head">
        <div>
          <span className="small muted">{role.family}</span>
          <h1>{role.title}</h1>
          <p className="sub">Learned from <b className="num">{role.n.toLocaleString()}</b> people{role.n_by_year ? ` (${Object.entries(role.n_by_year).filter(([, v]) => v).map(([y, v]) => `${v.toLocaleString()} in ${y}`).join(', ')})` : ''}, {role.n_early.toLocaleString()} of them early-career. Survey answer: {role.survey_label}.</p>
        </div>
        <div className="cta" style={{ marginTop: 0 }}>
          {tracked ? <button className="btn" onClick={() => actions.untrack(roleId)}>Stop tracking</button> : <button className="btn primary" onClick={() => actions.track(roleId)}>Track this career</button>}
          <button className="btn" onClick={() => go('jobs?role=' + roleId)}>See jobs</button>
        </div>
      </div>

      <div className="meters">
        <Meter big value={cov} ghost={cov + plan.slice(0, 3).reduce((a, g) => a + g.gain, 0)} label="Your stack match" right={pct(cov)} />
        <div className="small">
          <b>Coach brief</b>
          <p className="mt0">{coach.stand}</p>
          <p style={{ marginTop: 6 }}>{coach.move}</p>
          <p className="muted small" style={{ marginTop: 6 }}>Written from the numbers on this page, not by a chatbot. The striped bar shows your match after the first three steps.</p>
        </div>
      </div>

      <section>
        <h2 className="sec">Your plan <span className="muted small">ordered so foundations come first</span></h2>
        {plan.length === 0 && <Empty title="No gaps left in this role's common stack" />}
        {plan.map((g, i) => {
          const s = model.byId[g.id]; const d = done(g.id); const n = (d.learn ? 1 : 0) + (d.build ? 1 : 0) + (d.cert ? 1 : 0);
          const certs = certsFor(g.id);
          return (
            <details key={g.id} className={'skill ' + (n === 0 ? 'gap' : 'learning')} open={i === 0}>
              <summary>
                <span className="num muted">{String(i + 1).padStart(2, '0')}</span>
                <span className="sname">{s.name}</span>
                <span className="small muted">{g.why}</span>
                
                <span className="pts num">+{Math.round(g.gain * 100)} pts</span>
              </summary>
              <div className="skill-body">
                {g.after.length > 0 && <p className="small">Comes after: {g.after.map(a => model.byId[a]?.name).filter(Boolean).join(', ')} (people who use {s.name} almost always use these too).</p>}
                <p className="small muted">{pct(g.p)} of everyone in the role uses it{g.pe !== null ? `, ${pct(g.pe)} of early-career ones` : ''}{g.lift >= 1.5 ? `, ${g.lift.toFixed(1)}x the rate across all developers` : ''}.</p>
                <div className="evidence">
                  <Check on={!!d.learn} disabled={!tracked} onChange={() => actions.step(roleId, g.id, 'learn')}><b>Learn</b> the basics</Check>
                  <div className="links" style={{ paddingLeft: 30, marginBottom: 6 }}>
                    {learnLinks(g.id, s.name).map(l => <a key={l.url} href={l.url} target="_blank" rel="noreferrer"><Icon name="ext" size={14} /><span>{l.title}</span><span className="muted small">{l.kind}</span></a>)}
                  </div>
                  <Check on={!!d.build} disabled={!tracked} onChange={() => actions.step(roleId, g.id, 'build')}><b>Build</b> proof</Check>
                  <p className="small" style={{ paddingLeft: 30, marginBottom: 6 }}>{buildBrief(s.name, role.title)}</p>
                  {certs.length > 0 && <>
                    <Check on={!!d.cert} disabled={!tracked} onChange={() => actions.step(roleId, g.id, 'cert')}><b>Certify</b> (optional)</Check>
                    <p className="small" style={{ paddingLeft: 30 }}>{certs.map(c => `${c.name} (${c.issuer})`).join(' or ')}</p>
                  </>}
                </div>
                {!tracked && <button className="link" onClick={() => actions.track(roleId)}>Track this career to tick steps off</button>}
              </div>
            </details>
          );
        })}
      </section>

      <div className="split">
        <section className="panel">
          <div className="panel-head"><h2>What people in this role use</h2>
            {canEarly && <div className="seg"><button className={view === 'all' ? 'on' : ''} onClick={() => setView('all')}>Everyone</button><button className={view === 'early' ? 'on' : ''} onClick={() => setView('early')}>Early-career</button></div>}
          </div>
          {tiers.map(([t, label]) => {
            const rows = prof.filter(p => p.tier === t); if (!rows.length) return null;
            return (
              <div key={t} className="tier"><h3>{label}</h3>
                <div className="rows">{rows.slice(0, 12).map(p => (
                  <div key={p.id} className="row">
                    <span className="grow"><span>{model.byId[p.id].name}{have.has(p.id) && <span className="tag st-proven" style={{ marginLeft: 8 }}>you</span>}{p.est && <span className="small muted" style={{ marginLeft: 8 }} title="This role's survey year did not ask about this tool, so the share is estimated from people's other tools">est.</span>}</span></span>
                    <span className="mini"><i style={{ width: pct(val(p)) }} /></span>
                    <span className="num w44 small">{pct(val(p))}</span>
                  </div>))}</div>
              </div>
            );
          })}
        </section>
        <section className="panel">
          <div className="panel-head"><h2>4-step plan</h2></div>
          <div className="weeks">{coach.weeks.map(w => <div key={w.w} className="week"><h3><span className="num muted">Step {w.w}</span> {w.title}</h3><p className="small">{w.text}</p></div>)}</div>
          {projects.length > 0 && <>
            <h4>Portfolio project ideas</h4>
            <div className="projects">{projects.map(p => (
              <div key={p.title} className="project"><b>{p.title}</b><span className="small">{p.brief}</span>
                {p.skills.length > 0 && <span className="small muted">Uses: {p.skills.map(s => model.byId[s]?.name).filter(Boolean).join(', ')}</span>}</div>))}</div>
          </>}
        </section>
      </div>
    </div>
  );
}

function Trend({ d }: { d: number }) {
  const up = d > 0;
  return <span className={'trend ' + (up ? 'up' : 'down')} title={`${up ? 'More' : 'Less'} common in this role in 2026 than in 2024`}>{up ? '▲' : '▼'} {Math.abs(Math.round(d * 100))} pts since 2024</span>;
}
