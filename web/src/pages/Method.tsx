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
        <p>{meta.source}: {meta.rows_raw.toLocaleString()} responses. BrightPath keeps people who work in one of {meta.roles} tech roles a student can aim for and who listed at least two tools: <b className="num">{meta.people.toLocaleString()}</b> people, {meta.early_career.toLocaleString()} of them with {meta.early_max_years} years of professional coding or less.</p>
        <p className="small muted" style={{ marginTop: 6 }}>Skills are the survey's own answers on languages, databases, cloud platforms, web frameworks, libraries, tools, embedded tools and a few developer tools ({meta.skills} after dropping anything used by fewer than 0.3%). Roles are the survey's “best describes your current job” answer.{meta.dropped_roles.length ? ` Dropped for too few answers: ${meta.dropped_roles.join(', ')}.` : ''}</p>
      </section>

      <section className="panel">
        <h2>Pipeline</h2>
        <ol className="pipe">
          <li><b>Profiles</b><span>For each role, the share of people who use each skill, the same for early-career people, and the lift over all developers. Tiers come from those shares: core 50%+, common 25–50%, distinctive at 2x the average.</span></li>
          <li><b>Role model</b><span>Multinomial logistic regression from skills to role. Classes are weighted so small roles count as much as full-stack, which is 40% of respondents; without that, the model mostly echoes how common each job is. Regularisation is chosen on a calibration split by macro F1, then the model is temperature-scaled.</span></li>
          <li><b>Ranking</b><span>The app ranks roles by a blend of that probability and your stack match. The blend weight (a = {sp.blend_alpha}) was picked on the calibration split with resumes cut to 3–5 skills, because students list few tools.</span></li>
          <li><b>Next skill</b><span>Within each role, how often people who use your skills also use each other skill, blended with how common it is in the role (blend {ns.blend}, chosen on the calibration split).</span></li>
          <li><b>Order</b><span>Prerequisites are mined from co-usage: A comes before B when at least 85% of B's users also use A, but not the other way round. Example: {firstPrereq(model)}.</span></li>
          <li><b>Benchmarks</b><span>Your stack match is compared with the spread of matches among early-career people in the same role.</span></li>
        </ol>
      </section>

      <section className="panel">
        <h2>How well it works</h2>
        <p className="small muted">Held-out test set of {m.split.test.toLocaleString()} people (train {m.split.train.toLocaleString()}, calibration {m.split.calibration.toLocaleString()}).</p>
        <div className="tablewrap"><table>
          <thead><tr><th>Role prediction, full skill lists</th><th className="num">Top-1</th><th className="num">Top-3</th><th className="num">Macro F1</th><th className="num">Balanced acc.</th></tr></thead>
          <tbody>{m.classifier.map((r: any) => <tr key={r.model}><td>{r.model}</td><td className="num">{pct(r.top1)}</td><td className="num">{pct(r.top3)}</td><td className="num">{r.macro_f1.toFixed(3)}</td><td className="num">{r.balanced_acc !== undefined ? pct(r.balanced_acc) : '—'}</td></tr>)}</tbody>
        </table></div>
        <div className="tablewrap mt"><table>
          <thead><tr><th>Student-like input (3–5 skills)</th><th className="num">Top-3</th></tr></thead>
          <tbody>
            <tr><td>Blend used in the app</td><td className="num">{pct(sp.blend_top3)}</td></tr>
            <tr><td>Logistic regression alone</td><td className="num">{pct(sp.logreg_top3)}</td></tr>
            <tr><td>Stack match alone</td><td className="num">{pct(sp.coverage_top3)}</td></tr>
            <tr><td>Most common role (baseline)</td><td className="num">{pct(sp.majority_top3)}</td></tr>
          </tbody>
        </table></div>
        <div className="tablewrap mt"><table>
          <thead><tr><th>Next-skill test: hide one real skill, rank the rest</th><th className="num">Hit@5</th><th className="num">MRR</th></tr></thead>
          <tbody>
            <tr><td>BrightPath (co-usage blend)</td><td className="num">{pct(ns.hit_at_5)}</td><td className="num">{ns.mrr.toFixed(3)}</td></tr>
            <tr><td>Popularity in the role (baseline)</td><td className="num">{pct(ns.baseline_hit_at_5)}</td><td className="num">{ns.baseline_mrr.toFixed(3)}</td></tr>
          </tbody>
        </table></div>
        <p className="small muted mt">Calibration error (ECE) went from {cal.ece_before} to {cal.ece_after} after temperature scaling (T = {cal.temperature}).</p>
      </section>

      <section className="panel">
        <h2>Limits</h2>
        <ul className="tight">
          <li>Survey respondents are self-selected Stack Overflow users. Students and some regions are under-represented.</li>
          <li>The survey asks about tools, not concepts. Statistics, algorithms, testing practice or Excel and BI tools are not measured, so they are not scored.</li>
          <li>Using a tool is not the same as an employer requiring it. Job postings are shown separately for that reason.</li>
          <li>The model predicts which role people with your stack hold. It cannot predict whether you will be hired.</li>
          <li>Many roles overlap (back-end and full-stack especially), which caps accuracy. Because full-stack is 40% of respondents, plain accuracy rewards guessing it; macro F1 and balanced accuracy treat every role equally.</li>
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
