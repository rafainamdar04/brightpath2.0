import { useEffect, useMemo, useState } from 'react';
import { Model, rank } from '../engine';
import { actions, useStore } from '../lib/store';
import { Empty, Icon, pct } from '../ui';

export type Job = { id: string; title: string; company: string; location: string; remote: boolean; url: string; source: string; date: string; skills: string[]; roles: string[] };
type Feed = { generated_at: string; sources: { name: string; url: string; count: number }[]; jobs: Job[] };

export function Jobs({ model }: { model: Model }) {
  const st = useStore();
  const have = useMemo(() => new Set(st.skills), [st.skills]);
  const qRole = new URLSearchParams(location.hash.split('?')[1] || '').get('role') || '';
  const top = useMemo(() => (st.skills.length ? rank(model, have)[0]?.role.id : ''), [model, have, st.skills.length]);
  const [role, setRole] = useState(qRole || st.tracked[0]?.roleId || top || '');
  const [remoteOnly, setRemoteOnly] = useState(false);
  const [feed, setFeed] = useState<Feed | null>(null);
  const [err, setErr] = useState(false);
  useEffect(() => { fetch('./jobs/jobs.json').then(r => (r.ok ? r.json() : Promise.reject())).then(setFeed).catch(() => setErr(true)); }, []);
  const city = st.city;
  const roleObj = model.roleById[role];

  const list = useMemo(() => {
    if (!feed) return [];
    const c = city.trim().toLowerCase();
    return feed.jobs
      .filter(j => !role || j.roles.includes(role))
      .filter(j => !remoteOnly || j.remote)
      .filter(j => !c || j.location.toLowerCase().includes(c))
      .map(j => ({ ...j, fit: j.skills.length ? j.skills.filter(s => have.has(s)).length / j.skills.length : 0 }))
      .sort((a, b) => b.fit - a.fit || b.date.localeCompare(a.date))
      .slice(0, 60);
  }, [feed, role, remoteOnly, city, have]);
  const remoteCount = useMemo(() => feed ? feed.jobs.filter(j => (!role || j.roles.includes(role)) && j.remote).length : 0, [feed, role]);

  const q = encodeURIComponent(roleObj ? roleObj.title.replace(/\(.*?\)/g, '').replace('/', ' ') : 'software developer');
  const loc = encodeURIComponent(city || '');
  const boards = [
    ['LinkedIn', `https://www.linkedin.com/jobs/search/?keywords=${q}&location=${loc}`],
    ['Indeed', `https://www.indeed.com/jobs?q=${q}&l=${loc}`],
    ['Naukri', `https://www.naukri.com/${encodeURIComponent((roleObj?.title || 'software developer').toLowerCase().replace(/[^a-z0-9]+/g, '-'))}-jobs${city ? '-in-' + encodeURIComponent(city.toLowerCase().replace(/[^a-z0-9]+/g, '-')) : ''}`],
    ['Wellfound', `https://wellfound.com/jobs`],
  ];

  return (
    <div className="page">
      <div className="page-head"><div><h1>Jobs</h1><p className="sub">Postings from free job APIs, tagged with the same skill model. Fit is the share of a posting's tools that you already use.</p></div></div>
      <div className="panel filters">
        <div className="filters-row">
          <div className="field"><label className="field-label" htmlFor="jr">Role</label>
            <select id="jr" value={role} onChange={e => setRole(e.target.value)}><option value="">Any role</option>{model.roles.map(r => <option key={r.id} value={r.id}>{r.title}</option>)}</select></div>
          <div className="field"><label className="field-label" htmlFor="jc">City or country</label>
            <input id="jc" value={city} placeholder="e.g. Mumbai, Berlin, India" onChange={e => actions.setCity(e.target.value)} /></div>
          <div className="field inline" style={{ alignSelf: 'end', paddingBottom: 8 }}><label className="check" style={{ padding: 0 }}><input type="checkbox" checked={remoteOnly} onChange={() => setRemoteOnly(!remoteOnly)} style={{ position: 'static', opacity: 1, width: 'auto', height: 'auto' }} /> Remote only</label></div>
        </div>
        <div className="small">Search job boards near you: {boards.map(([n, u], i) => <span key={n}>{i ? ' · ' : ''}<a href={u} target="_blank" rel="noreferrer">{n}</a></span>)}</div>
      </div>
      {err && <Empty title="The live job feed is not available right now"><p>Use the job board links above to search for this role near you.</p></Empty>}
      {feed && (
        <>
          <p className="small muted">{list.length} postings{city ? ` in “${city}”` : ''}{city && remoteCount ? `, plus ${remoteCount} remote ones (untick the city to see them)` : ''}. Feed updated {new Date(feed.generated_at).toLocaleDateString()} from {feed.sources.filter(s => s.count > 0).map(s => s.name).join(' and ')}.</p>
          {list.length === 0 && <Empty title="No postings match these filters"><p>Try a wider location, another role, or the job board links above.</p></Empty>}
          <div className="career-list">
            {list.map(j => (
              <a key={j.id} className="crow" href={j.url} target="_blank" rel="noreferrer" style={{ textDecoration: 'none', color: 'inherit' }}>
                <div className="grow"><b>{j.title}</b><span className="small muted">{j.company} · <Icon name="pin" size={12} /> {j.location || 'Not stated'}{j.remote ? ' · remote' : ''} · {j.source}</span>
                  {j.skills.length > 0 && <span className="chips" style={{ marginTop: 6 }}>{j.skills.slice(0, 8).map(s => <span key={s} className={'tag ' + (have.has(s) ? 'st-proven' : 'st-claimed')}>{model.byId[s]?.name || s}</span>)}</span>}
                </div>
                <div className="fitcol"><span className="big num">{j.skills.length ? pct(j.fit) : '—'}</span><span className="small muted">fit</span></div>
              </a>
            ))}
          </div>
        </>
      )}
    </div>
  );
}
