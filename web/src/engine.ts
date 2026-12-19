// BrightPath engine: runs the trained model in the browser. No server, no LLM.
export type Skill = { id: string; label: string; name: string; cat: string; aliases: string[]; exact: string[]; share: number; n: number };
export type ProfileRow = { id: string; p: number; lift: number; tier: 'core' | 'common' | 'distinctive' | 'occasional'; pe: number | null; trend?: number; est?: boolean };
export type Role = {
  id: string; title: string; family: string; survey_label: string; n: number; n_by_year?: Record<string, number>; n_early: number; share: number;
  profile: ProfileRow[]; next: { cols: string[]; co: (number | null)[][] };
};
export type Classifier = { skills: string[]; roles: string[]; temperature: number; alpha: number; beta?: number; log_prior?: number[]; cov_min_p: number; intercept: number[]; coef: number[][] };
export type Bench = Record<string, { n: number; early: boolean; deciles: number[] }>;
export type Metrics = any;
export type Meta = { source: string; years?: string[]; people_by_year?: Record<string, number>; license: string; source_url: string; rows_raw: number; people: number; early_career: number; early_max_years: number; skills: number; roles: number; dropped_roles: string[]; generated_at: string; synthetic: boolean };
export const NOT_GOAL = new Set<string>();
export type Model = {
  skills: Skill[]; roles: Role[]; clf: Classifier; prereqs: Record<string, { id: string; p: number }[]>; bench: Bench; metrics: Metrics; meta: Meta;
  byId: Record<string, Skill>; roleById: Record<string, Role>; profMap: Record<string, Record<string, ProfileRow>>;
};

export async function loadModel(base = './model/'): Promise<Model> {
  const get = (f: string) => fetch(base + f).then(r => { if (!r.ok) throw new Error(f + ' ' + r.status); return r.json(); });
  const [skills, roles, clf, prereqs, bench, metrics, meta] = await Promise.all(
    ['skills.json', 'roles.json', 'classifier.json', 'prereqs.json', 'benchmarks.json', 'metrics.json', 'meta.json'].map(get));
  return buildModel({ skills, roles, clf, prereqs, bench, metrics, meta });
}

export function buildModel(m: Omit<Model, 'byId' | 'roleById' | 'profMap'>): Model {
  const byId: Record<string, Skill> = {}; m.skills.forEach(s => (byId[s.id] = s));
  const roleById: Record<string, Role> = {}; m.roles.forEach(r => (roleById[r.id] = r));
  const profMap: Record<string, Record<string, ProfileRow>> = {};
  m.roles.forEach(r => { profMap[r.id] = {}; r.profile.forEach(p => (profMap[r.id][p.id] = p)); });
  return { ...m, byId, roleById, profMap };
}

// ---------- resume skill extraction
const esc = (s: string) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
function boundary(a: string, flags: string) {
  // word-ish boundaries that also work for c++, c#, .net, node.js
  return new RegExp(`(^|[^A-Za-z0-9+#.])${esc(a)}(?![A-Za-z0-9+#]|\\.[A-Za-z0-9])`, flags);
}
export type Found = { id: string; hits: number; snippet: string };
export function extractSkills(model: Model, text: string): Found[] {
  const out: Found[] = [];
  const clean = text.replace(/\s+/g, ' ');
  for (const s of model.skills) {
    let hits = 0, idx = -1;
    for (const a of s.aliases) {
      const re = boundary(a, 'gi'); let mm: RegExpExecArray | null;
      while ((mm = re.exec(clean))) { hits++; if (idx < 0) idx = mm.index; }
    }
    for (const a of s.exact) {
      // single-letter / ambiguous names: exact case, and for C and R only inside a list or after "in"/"using"
      const re = boundary(a, 'g'); let mm: RegExpExecArray | null;
      while ((mm = re.exec(clean))) {
        const around = clean.slice(Math.max(0, mm.index - 18), mm.index + a.length + 18);
        const listy = /[,;|•\/(]\s*$|^\s*[,;|•\/)]/.test(clean.slice(Math.max(0, mm.index - 3), mm.index + 1)) ||
          /[,;|•\/)]/.test(clean.slice(mm.index + 1 + a.length, mm.index + a.length + 3)) || /\b(in|using|with|language[s]?:?)\s*$/i.test(clean.slice(Math.max(0, mm.index - 14), mm.index + 1));
        if (a.length > 2 || listy) { hits++; if (idx < 0) idx = mm.index; void around; }
      }
    }
    if (hits) out.push({ id: s.id, hits, snippet: clean.slice(Math.max(0, idx - 40), idx + 60).trim() });
  }
  return out.sort((a, b) => b.hits - a.hits);
}

// ---------- scoring
export function vec(model: Model, have: Set<string>) { return model.clf.skills.map(s => (have.has(s) ? 1 : 0)); }

export function probs(model: Model, have: Set<string>): number[] {
  const x = vec(model, have); const { coef, intercept, temperature, beta = 1, log_prior } = model.clf;
  // remove part of the role prior so big roles (full-stack) don't win just by being common
  const z = coef.map((w, r) => (intercept[r] + w.reduce((a, wi, i) => a + wi * x[i], 0) - (1 - beta) * (log_prior ? log_prior[r] : 0)) / temperature);
  const mx = Math.max(...z); const e = z.map(v => Math.exp(v - mx)); const s = e.reduce((a, b) => a + b, 0);
  return e.map(v => v / s);
}

/** Share of a role's usual stack you already have: sum of P(skill|role) over your skills / sum over the role's stack (skills used by >= 10%). */
export function coverage(model: Model, roleId: string, have: Set<string>): number {
  let num = 0, den = 0;
  for (const p of model.roleById[roleId].profile) {
    if (p.p < model.clf.cov_min_p) continue;
    den += p.p; if (have.has(p.id)) num += p.p;
  }
  return den ? num / den : 0;
}

export type Match = { role: Role; prob: number; cov: number; score: number; pct: number | null; shared: ProfileRow[]; missingCore: ProfileRow[] };
export function rank(model: Model, have: Set<string>): Match[] {
  const pr = probs(model, have); const a = model.clf.alpha;
  const covs = model.clf.roles.map(r => coverage(model, r, have));
  const cs = covs.reduce((x, y) => x + y, 0) || 1;
  return model.clf.roles.map((rid, i) => {
    const role = model.roleById[rid];
    const shared = role.profile.filter(p => have.has(p.id) && p.p >= 0.1).sort((x, y) => y.p * Math.log(1 + y.lift) - x.p * Math.log(1 + x.lift));
    const missingCore = role.profile.filter(p => !have.has(p.id) && !NOT_GOAL.has(p.id) && (p.tier === 'core' || p.tier === 'common'));
    return { role, prob: pr[i], cov: covs[i], score: a * pr[i] + (1 - a) * covs[i] / cs, pct: percentile(model, rid, covs[i]), shared, missingCore };
  }).sort((x, y) => y.score - x.score);
}

/** Where your coverage sits among early-career people in this role (from deciles). */
export function percentile(model: Model, roleId: string, cov: number): number | null {
  const b = model.bench[roleId]; if (!b) return null;
  let k = 0; for (const d of b.deciles) if (cov >= d) k++;
  return k * 10; // "you cover at least as much as ~k*10% of them"
}

// ---------- gap plan
export type Gap = { id: string; p: number; pe: number | null; lift: number; tier: string; score: number; gain: number; after: string[]; why: string; trend?: number };
export function gaps(model: Model, roleId: string, have: Set<string>, limit = 12): Gap[] {
  const role = model.roleById[roleId];
  const cols = role.next.cols; const pos: Record<string, number> = {}; cols.forEach((c, i) => (pos[c] = i));
  const rows = [...have].filter(h => h in pos).map(h => pos[h]);
  const lam = model.metrics?.next_skill?.blend ?? 0.5;
  const base = coverage(model, roleId, have);
  const out: Gap[] = [];
  cols.forEach((c, j) => {
    if (have.has(c) || NOT_GOAL.has(c)) return;
    const pr = model.profMap[roleId][c]?.p ?? 0;
    let cond = pr;
    const vals = rows.map(i => role.next.co[i][j]).filter((v): v is number => v !== null);
    if (vals.length) cond = vals.reduce((a, b) => a + b, 0) / vals.length / 100;
    const score = lam * cond + (1 - lam) * pr;
    const nh = new Set(have); nh.add(c);
    const gain = coverage(model, roleId, nh) - base;
    const pre = (model.prereqs[c] || []).map(x => x.id).filter(x => !have.has(x));
    const prof = model.profMap[roleId][c];
    const why = vals.length
      ? `${Math.round(cond * 100)}% of people in the role with skills like yours use it`
      : prof?.est
        ? `about ${Math.round(pr * 100)}% of people in the role use it (estimated)`
        : `${Math.round(pr * 100)}% of people in the role use it`;
    out.push({ id: c, p: pr, pe: prof?.pe ?? null, lift: prof?.lift ?? 1, tier: prof?.tier ?? 'occasional', score, gain, after: pre, why, trend: prof?.trend });
  });
  out.sort((a, b) => b.score - a.score);
  // keep steps that matter: used by at least 20% of the role (or of people like you)
  const strong = out.filter(g => g.score >= 0.2);
  const top = (strong.length >= 3 ? strong : out).slice(0, limit);
  // prerequisite order: a skill moves after any of its foundations that are also in the plan
  const ids = new Set(top.map(g => g.id)); const placed: Gap[] = []; const done = new Set<string>();
  const visit = (g: Gap, depth = 0) => {
    if (done.has(g.id) || depth > 5) return;
    for (const a of g.after) { const f = top.find(t => t.id === a); if (f && ids.has(a)) visit(f, depth + 1); }
    if (!done.has(g.id)) { done.add(g.id); placed.push(g); }
  };
  top.forEach(g => visit(g));
  return placed;
}

export function whatIf(model: Model, have: Set<string>, add: string) {
  const before = rank(model, have); const nh = new Set(have); nh.add(add); const after = rank(model, nh);
  const pos = (ms: Match[], id: string) => ms.findIndex(m => m.role.id === id);
  return after.slice(0, 8).map(m => ({ role: m.role, cov: m.cov, covBefore: before.find(b => b.role.id === m.role.id)!.cov, move: pos(before, m.role.id) - pos(after, m.role.id) }));
}
