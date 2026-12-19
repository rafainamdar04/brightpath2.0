import { useMemo, useRef, useState } from 'react';
import { extractSkills, Model, NOT_GOAL, rank } from '../engine';
import { actions, go, useStore } from '../lib/store';
import { fileToText } from '../lib/parse';
import { Icon } from '../ui';

const SAMPLE = `Priya Sharma — B.Tech Computer Engineering, 2026
Skills: Python, SQL, pandas, NumPy, scikit-learn, Jupyter, Git, HTML/CSS, JavaScript
Projects: Built a churn prediction model in Python with scikit-learn; dashboard with React; stored data in PostgreSQL.
Internship: Data intern, cleaned sales data with pandas and wrote SQL reports.`;

export function Home({ model }: { model: Model }) {
  const st = useStore();
  const [text, setText] = useState('');
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState('');
  const fileRef = useRef<HTMLInputElement>(null);

  const run = (t: string, name = '') => {
    const found = extractSkills(model, t).map(f => f.id);
    actions.setSkills(found, 'resume', found, name);
    go('review');
  };
  const onFile = async (f?: File) => {
    if (!f) return; setErr(''); setBusy(true);
    try { const t = await fileToText(f); if (t.trim().length < 30) throw new Error('No readable text found. If it is a scanned PDF, paste the text instead.'); run(t, f.name); }
    catch (e: any) { setErr(e.message || String(e)); } finally { setBusy(false); }
  };

  return (
    <div className="page welcome">
      <div>
        <h1>See which tech careers your skills already point to, and what to build next.</h1>
        <p className="lede">BrightPath compares your stack with {model.meta.people.toLocaleString()} working developers from the {model.meta.source}. Every number it shows comes from that data.</p>
        {st.skills.length > 0 && <div className="cta"><button className="btn primary" onClick={() => go('matches')}>Continue with your {st.skills.length} skills</button><button className="btn ghost" onClick={() => actions.reset()}>Start over</button></div>}
      </div>
      <ol className="flow">
        <li><b>Upload a resume</b><span>PDF, DOCX or text. It is read in your browser and never uploaded.</span></li>
        <li><b>Check the skills</b><span>Add anything the parser missed.</span></li>
        <li><b>See your matches</b><span>Roles ranked by how people with your stack actually work.</span></li>
        <li><b>Close the gaps</b><span>Courses, projects and certificates, tracked per career.</span></li>
      </ol>
      <section className="panel">
        <div className="panel-head"><h2>Start from your resume</h2></div>
        <div className="drop" onDragOver={e => e.preventDefault()} onDrop={e => { e.preventDefault(); onFile(e.dataTransfer.files[0]); }}>
          <Icon name="file" size={28} />
          <div><b>Drop a resume here</b><span className="small muted">PDF, DOCX or TXT · stays on your device</span></div>
          <input ref={fileRef} type="file" accept=".pdf,.docx,.txt,.md" hidden onChange={e => onFile(e.target.files?.[0])} />
          <button className="btn primary" disabled={busy} onClick={() => fileRef.current?.click()}>{busy ? 'Reading…' : 'Choose file'}</button>
        </div>
        {err && <p className="error">{err}</p>}
        <label className="field-label" htmlFor="paste">Or paste resume text</label>
        <textarea id="paste" rows={7} value={text} onChange={e => setText(e.target.value)} placeholder="Paste your skills, projects and experience…" />
        <div className="cta">
          <button className="btn primary" disabled={text.trim().length < 20} onClick={() => run(text)}>Find my skills</button>
          <button className="btn" onClick={() => { setText(SAMPLE); }}>Use a sample resume</button>
          <button className="btn ghost" onClick={() => { actions.setSkills([], 'manual', []); go('review'); }}>Pick skills by hand</button>
        </div>
      </section>
    </div>
  );
}

export function Review({ model }: { model: Model }) {
  const st = useStore();
  const [q, setQ] = useState('');
  const have = new Set(st.skills); const found = new Set(st.found);
  const groups = useMemo(() => {
    const g: Record<string, typeof model.skills> = {};
    model.skills.forEach(s => { (g[s.cat] = g[s.cat] || []).push(s); });
    Object.values(g).forEach(a => a.sort((x, y) => y.share - x.share));
    return g;
  }, [model]);
  // "did we miss" suggestions: skills that people with your stack very often also list
  const suggest = useMemo(() => {
    if (!st.skills.length) return [];
    const score: Record<string, number> = {};
    // only from the roles your current stack points to, so a data resume isn't offered embedded tools
    const near = new Set(rank(model, have).slice(0, 3).map(m => m.role.id));
    for (const r of model.roles.filter(x => near.has(x.id))) {
      const cols = r.next.cols; const pos: Record<string, number> = {}; cols.forEach((c, i) => (pos[c] = i));
      const rows = st.skills.filter(s => s in pos).map(s => pos[s]); if (!rows.length) continue;
      cols.forEach((c, j) => {
        if (have.has(c) || NOT_GOAL.has(c)) return;
        const v = rows.map(i => r.next.co[i][j]).filter((x): x is number => x !== null);
        if (v.length) score[c] = Math.max(score[c] || 0, v.reduce((a, b) => a + b, 0) / v.length);
      });
    }
    return Object.entries(score).filter(([, v]) => v >= 45).sort((a, b) => b[1] - a[1]).slice(0, 10).map(([k]) => k);
  }, [st.skills, model]);
  const ql = q.trim().toLowerCase();

  return (
    <div className="page">
      <div className="page-head">
        <div>
          <h1>Check your skills</h1>
          <p className="sub">{st.source === 'resume' ? <>Found <b>{found.size}</b> skills{st.resumeName ? <> in <span className="num">{st.resumeName}</span></> : null}. Untick anything wrong and add what the parser missed.</> : <>Tick the tools you have used in a project, course or job.</>}</p>
        </div>
        <button className="btn primary lg" disabled={!st.skills.length} onClick={() => go('matches')}>See my matches ({st.skills.length})</button>
      </div>
      {suggest.length > 0 && (
        <section className="callout">
          <b>Did we miss these?</b><span className="small muted">People with a stack like yours usually also use them.</span>
          <div className="chips" style={{ flexBasis: '100%' }}>
            {suggest.map(id => <button key={id} className="chip btnchip" onClick={() => actions.toggleSkill(id)}><Icon name="plus" size={14} />{model.byId[id].name}</button>)}
          </div>
        </section>
      )}
      {st.skills.length > 0 && (
        <section className="panel">
          <div className="panel-head"><h2>Your skills</h2><span className="small muted">tap to remove</span></div>
          <div className="chips">
            {st.skills.map(id => model.byId[id] && <button key={id} className="chip on btnchip" onClick={() => actions.toggleSkill(id)}>{found.has(id) && <i className="found" title="found in resume" />}{model.byId[id].name}<Icon name="x" size={13} /></button>)}
          </div>
        </section>
      )}
      <section className="panel">
        <div className="panel-head"><h2>All skills in the survey</h2><span className="small muted num">{model.skills.length} tools, most used first</span></div>
        <div className="search"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><circle cx="11" cy="11" r="7" /><path d="M20 20l-4-4" /></svg>
          <input type="search" placeholder="Search, e.g. Docker, pandas, Flutter" value={q} onChange={e => setQ(e.target.value)} /></div>
        {Object.entries(groups).map(([cat, list]) => {
          const vis = list.filter(s => !ql || s.name.toLowerCase().includes(ql) || s.aliases.some(a => a.includes(ql)));
          if (!vis.length) return null;
          return (
            <fieldset key={cat} className="skillset"><legend>{cat}<span className="muted num small">{vis.length}</span></legend>
              <div className="chips">{vis.map(s => (
                <button key={s.id} className={'chip btnchip' + (have.has(s.id) ? ' on' : '')} aria-pressed={have.has(s.id)} onClick={() => actions.toggleSkill(s.id)} title={`${Math.round(s.share * 100)}% of developers in the data use it`}>{s.name}</button>
              ))}</div>
            </fieldset>
          );
        })}
      </section>
    </div>
  );
}
