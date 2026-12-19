import { Model } from '../engine';
import { pct } from '../ui';

export function Method({ model }: { model: Model }) {
  const m = model.metrics; const meta = model.meta;
  const ns = m.next_skill; const sp = m.classifier_sparse_input; const cal = m.calibration;
  return (
    <div className="page prose">
      <div><h1>Data and method</h1>
        <p className="lede">BrightPath does not use hand-written career lists or an LLM to recommend. Every role profile, ranking and next step is learned from survey answers, and each model is tested against a simple baseline on people it never saw.</p></div>
      {meta.synthetic && <div className="callout" style={{ borderLeftColor: 'var(--danger)' }}><b>This build uses synthetic test data.</b><span className="small">The numbers below are not real. The deployed site is trained on the real survey in CI.</span></div>}

      <section className="panel">
        <h2>Data</h2>
        <p>{meta.source}: {meta.rows_raw.toLocaleString()} responses. BrightPath keeps people who work in one of {meta.roles} tech roles a student can aim for and who listed at least two tools: <b className="num">{meta.people.toLocaleString()}</b> people{meta.people_by_year ? ` (${Object.entries(meta.people_by_year).map(([y, n]) => `${n.toLocaleString()} from ${y}`).join(', ')})` : ''}, {meta.early_career.toLocaleString()} of them with {meta.early_max_years} years of professional experience or less.</p>
        {meta.years && meta.years.length > 1 && <p className="small" style={{ marginTop: 6 }}>The two surveys asked about partly different tools: 2024 covered libraries like pandas and PyTorch, 2026 added testing, security and AI framework tools. Every number counts only people whose survey year asked about that tool; within a year, leaving a tool question blank counts as using none of its options. Roles that only one year offered (AI/ML engineer, solutions engineer and support engineer in 2026; blockchain in 2024) are learned from that year. I tried showing how common each tool became between 2024 and 2026, but the 2026 survey reworded its answer lists (for example, shells are listed separately), so the differences mostly measured the questionnaire. Those trend arrows are switched off. Where a role's year did not ask about a tool (AI/ML engineer only exists in 2026, which did not ask about pandas, scikit-learn or PyTorch), the share is estimated: a logistic regression learns, from people who were asked, how that tool goes with the tools both years asked about, and averages its predictions over the role. These shares are marked “est.” on role pages, and the role model is trained on the same filled-in values.</p>}
        <p className="small muted" style={{ marginTop: 6 }}>Skills are the survey's own answers on languages, databases, cloud platforms, web frameworks, libraries, tools, embedded tools and a few developer tools ({meta.skills} after dropping anything used by fewer than 0.3%). Roles are the survey's “best describes your current job” answer.{meta.dropped_roles.length ? ` Dropped for too few answers: ${meta.dropped_roles.join(', ')}.` : ''}</p>
      </section>

      <section className="panel">
        <h2>Pipeline</h2>
        <ol className="pipe">
          <li><b>Profiles</b><span>For each role, the share of people who use each skill, the same for early-career people, and the lift over all developers. Tiers come from those shares: core 50%+, common 25–50%, distinctive at 2x the average.</span></li>
          <li><b>Role model</b><span>Two candidates are trained: Naive Bayes built from the role profiles, and logistic regression where a skill someone was not asked about is filled with its overall share. The pipeline keeps whichever ranks roles better on the calibration split; this build uses {(model.clf as any).kind === 'naive_bayes' ? 'Naive Bayes' : 'logistic regression'}. It is then temperature-scaled.</span></li>
          <li><b>Ranking</b><span>Full-stack developers are the largest group, so a plain model mostly answers “full-stack”. The app removes {Math.round((1 - sp.beta) * 100)}% of each role's head start (its prior) and blends the result with your stack match: {Math.round(sp.alpha * 100)}% role fit, {Math.round((1 - sp.alpha) * 100)}% stack match. Both settings were picked on the calibration split to maximise top-3 recall averaged over roles (so every role counts the same), half on full skill lists and half on lists cut to 3–5 skills, because students list few tools.</span></li>
          <li><b>Next skill</b><span>Within each role, how often people who use your skills also use each other skill{ns.blend < 1 ? `, blended with how common it is in the role (weight ${ns.blend})` : ''}. The calibration split chose this over plain popularity in the role.</span></li>
          <li><b>Order</b><span>Prerequisites are mined from co-usage: A comes before B when at least 85% of B's users also use A, but not the other way round. Example: {firstPrereq(model)}.</span></li>
          <li><b>Benchmarks</b><span>Your stack match is compared with the spread of matches among early-career people in the same role.</span></li>
        </ol>
      </section>

      <section className="panel">
        <h2>How well it works</h2>
        <p className="small muted">Held-out test set of {m.split.test.toLocaleString()} people (train {m.split.train.toLocaleString()}, calibration {m.split.calibration.toLocaleString()}).</p>
        <div className="tablewrap"><table>
          <thead><tr><th>Role prediction, full skill lists</th><th className="num">Top-1</th><th className="num">Top-3</th><th className="num">Top-3, every role equal</th><th className="num">Macro F1</th></tr></thead>
          <tbody>{m.classifier.map((r: any) => <tr key={r.model}><td>{r.model}</td><td className="num">{pct(r.top1)}</td><td className="num">{pct(r.top3)}</td><td className="num">{r.top3_per_role !== undefined ? pct(r.top3_per_role) : '—'}</td><td className="num">{r.macro_f1.toFixed(3)}</td></tr>)}</tbody>
        </table></div>
        <div className="tablewrap mt"><table>
          <thead><tr><th>Student-like input (3–5 skills)</th><th className="num">Top-3</th><th className="num">Top-3, every role equal</th></tr></thead>
          <tbody>
            {[['BrightPath ranking', sp.app], ['Logistic regression alone', sp.logreg], ['Stack match alone', sp.coverage], ['Most common role (baseline)', sp.majority]].map(([n, v]: any) => v && (
              <tr key={n}><td>{n}</td><td className="num">{pct(v.top3)}</td><td className="num">{pct(v.top3_per_role)}</td></tr>))}
          </tbody>
        </table></div>
        <div className="tablewrap mt"><table>
          <thead><tr><th>Next-skill test: hide one real skill, rank the rest</th><th className="num">Hit@5</th><th className="num">MRR</th></tr></thead>
          <tbody>
            <tr><td>BrightPath (co-usage blend)</td><td className="num">{pct(ns.hit_at_5)}</td><td className="num">{ns.mrr.toFixed(3)}</td></tr>
            <tr><td>Popularity in the role (baseline)</td><td className="num">{pct(ns.baseline_hit_at_5)}</td><td className="num">{ns.baseline_mrr.toFixed(3)}</td></tr>
          </tbody>
        </table></div>
        {m.by_year && <p className="small muted mt">By survey year, top-3 for every role equal: {Object.entries(m.by_year).map(([y, r]: any) => `${y} ${pct(r.top3_per_role)}`).join(', ')}.</p>}
        <p className="small muted mt">Calibration error (ECE) went from {cal.ece_before} to {cal.ece_after} after temperature scaling (T = {cal.temperature}).</p>
      </section>

      <section className="panel">
        <h2>Limits</h2>
        <ul className="tight">
          <li>Survey respondents are self-selected Stack Overflow users. Students and some regions are under-represented, and the 2026 survey had fewer answers to its tool questions than 2024.</li>
          <li>The survey asks about tools, not concepts. Statistics, algorithms, testing practice or Excel and BI tools are not measured, so they are not scored.</li>
          <li>Using a tool is not the same as an employer requiring it. Job postings are shown separately for that reason.</li>
          <li>The model predicts which role people with your stack hold. It cannot predict whether you will be hired.</li>
          <li>Many roles overlap (back-end and full-stack especially), which caps accuracy. Because full-stack is the largest group, plain accuracy rewards guessing it. The “every role equal” columns and macro F1 count each role the same, which is what the app is tuned for, so its plain top-3 is lower than the unadjusted model's.</li>
          <li>Package managers and trackers (pip, npm, Jira and similar) count as signals but are not shown as learning goals.</li>
        </ul>
      </section>
      <p className="attrib">Data: Stack Overflow Annual Developer Survey, licensed under the Open Database License (ODbL) 1.0; contents under the Database Contents License (DbCL) 1.0. Model built {new Date(meta.generated_at).toLocaleString()}. Learning links are suggestions and do not affect any ranking.</p>
    </div>
  );
}
function firstPrereq(model: Model) {
  const e = Object.entries(model.prereqs).find(([k, v]) => v.length && model.byId[k] && model.byId[v[0].id]);
  if (!e) return 'none found in this build';
  return `${model.byId[e[1][0].id].name} before ${model.byId[e[0]].name} (${pct(e[1][0].p)} of ${model.byId[e[0]].name} users also use ${model.byId[e[1][0].id].name})`;
}
