import { useEffect, useState } from 'react';
import { loadModel, Model } from './engine';
import { useRoute, useStore, go } from './lib/store';
import { Home, Review } from './pages/Assess';
import { Matches } from './pages/Matches';
import { RolePage } from './pages/RolePage';
import { Dashboard } from './pages/Dashboard';
import { Jobs } from './pages/Jobs';
import { Method } from './pages/Method';
import { Icon } from './ui';

export default function App() {
  const [model, setModel] = useState<Model | null>(null);
  const [err, setErr] = useState('');
  useEffect(() => { loadModel().then(setModel).catch(e => setErr(String(e))); }, []);
  const route = useRoute();
  const st = useStore();
  const page = (route[0] || 'home').split('?')[0];

  if (err) return <div className="boot"><b>The model files did not load.</b><span className="small">{err}</span></div>;
  if (!model) return <div className="boot"><span className="num">loading model…</span></div>;

  const nav: [string, string, string][] = [
    ['home', 'Assess', 'scan'], ['matches', 'Career matches', 'rank'], ['dashboard', 'Progress', 'check'],
    ['jobs', 'Jobs', 'brief'], ['method', 'Data and method', 'flask'],
  ];
  const body = (() => {
    switch (page) {
      case 'review': return <Review model={model} />;
      case 'matches': return <Matches model={model} />;
      case 'role': return <RolePage key={route[1]} model={model} roleId={route[1]} />;
      case 'dashboard': return <Dashboard model={model} />;
      case 'jobs': return <Jobs model={model} />;
      case 'method': return <Method model={model} />;
      default: return <Home model={model} />;
    }
  })();
  return (
    <div className="shell">
      <aside className="rail">
        <a className="brand" href="#/"><Logo /> BrightPath</a>
        <nav aria-label="Main"><ul>
          {nav.map(([k, label, ic]) => (
            <li key={k}><a href={'#/' + (k === 'home' ? '' : k)} className={page === k || (k === 'home' && page === 'review') ? 'on' : ''}><Icon name={ic} />{label}</a></li>
          ))}
        </ul></nav>
        {st.tracked.length > 0 && (
          <div className="rail-track"><h2>Tracking</h2><ul>
            {st.tracked.map(t => {
              const r = model.roleById[t.roleId]; if (!r) return null;
              return <li key={t.roleId}><a href={'#/role/' + t.roleId} className={route[1] === t.roleId ? 'on' : ''}><span className="tt">{r.title}</span></a></li>;
            })}
          </ul></div>
        )}
        <div className="rail-foot small muted">
          <span>Model: {model.meta.source}</span>
          <span className="num">{model.meta.people.toLocaleString()} people · {model.meta.roles} roles</span>
          {model.meta.synthetic && <b style={{ color: 'var(--danger)' }}>Synthetic test data</b>}
        </div>
      </aside>
      <main>
        {body}
        <footer className="foot">
          BrightPath recommends from survey data, not guesses. Data: <a href="https://survey.stackoverflow.co/" target="_blank" rel="noreferrer">Stack Overflow Developer Survey {model.meta.source.slice(-4)}</a>, ODbL 1.0.
          {' '}Your resume and progress stay in this browser. <button className="link" onClick={() => go('method')}>How it works</button>
        </footer>
      </main>
      <nav className="tabbar" aria-label="Main">
        {nav.map(([k, label, ic]) => <a key={k} href={'#/' + (k === 'home' ? '' : k)} className={page === k ? 'on' : ''}><Icon name={ic} /><span>{label.split(' ')[0]}</span></a>)}
      </nav>
    </div>
  );
}

function Logo() {
  return <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="var(--accent)" strokeWidth="2"><path d="M3 20h18" /><path d="M5 16l4-5 4 3 6-8" /><circle cx="19" cy="6" r="2" fill="var(--accent)" /></svg>;
}
