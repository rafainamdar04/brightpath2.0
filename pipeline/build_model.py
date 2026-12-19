"""BrightPath model pipeline (2024 + 2026 Stack Overflow Developer Surveys).

Everything the app recommends is learned from survey answers (ODbL 1.0):
  1. role profiles      P(skill | role), early-career view, lift, learned tiers, 2024 -> 2026 trend
  2. role model         Bernoulli Naive Bayes built from the profiles, temperature-calibrated; the app removes part of
                        each role's prior and blends in stack coverage (both tuned on a calibration split)
  3. next-skill model   within-role co-usage blended with role popularity (blend tuned on the calibration split)
  4. prerequisites      asymmetric implications mined from co-usage
  5. benchmarks         where early-career people in each role sit on stack coverage
Combining years: the two surveys asked about partly different tools. Every estimate only counts people whose survey
year asked about that tool, so a 2026 respondent is never treated as "not using pandas" just because 2026 did not
ask about pandas. Within a year, a blank multi-select counts as "none of these".

usage: python build_model.py <out_dir> --survey 2024=<csv> --survey 2026=<csv>
"""
import argparse, json, os, sys, time, warnings
warnings.filterwarnings("ignore", category=FutureWarning)
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.metrics import f1_score

sys.path.insert(0, os.path.dirname(__file__))
from crosswalk import QUESTIONS, skill_for
from roles import ROLES, label_map

YEARS = {
    "2024": {"role": "DevType", "exp": "YearsCodePro", "filter": ("MainBranch", {
        "I am a developer by profession", "I am not primarily a developer, but I write code sometimes as part of my work/studies"})},
    "2026": {"role": "Role", "exp": "WorkExp", "filter": ("CodeMain", {
        "I create code as a primary part of my job", "I create code occasionally", "I review/maintain code but rarely create it"})},
}
MIN_SKILL_SHARE, MIN_SKILL_COUNT = 0.003, 30
MIN_ROLE_N = 100
MIN_SKILLS_PER_PERSON = 2
EARLY_MAX_YEARS = 3
TREND_MIN_N, TREND_MIN_DELTA, TREND_MIN_Z = 100, 0.05, 3.0
# Off: 2026 reworded its answer lists (shells split out, role labels widened), so year-to-year
# differences mostly measured the questionnaire, not the field. Kept for a future like-for-like year.
TRENDS_ENABLED = False
# Trends only where both years asked the same kind of question with the same answer list. Tools like Docker, Make or
# Jupyter moved to differently worded questions in 2026, so a change there says more about the survey than the job.
COMPARABLE = [{"LanguageHaveWorkedWith", "LanguagesHaveWorkedWith"}, {"DatabaseHaveWorkedWith", "DatabasesHaveWorkedWith"},
              {"WebframeHaveWorkedWith", "WebFrameworkHaveWorkedWith"}]
SEED = 42


def years_num(v):
    if not isinstance(v, str) or v in ("NA", ""):
        return np.nan
    if v.startswith("Less than"):
        return 0.5
    if v.startswith("More than"):
        return 51.0
    try:
        return float(v)
    except ValueError:
        return np.nan


def load_year(year, path):
    cfg = YEARS[year]
    head = pd.read_csv(path, nrows=0).columns.tolist()
    qcols = [q for q in QUESTIONS if q in head]
    need = [cfg["role"], cfg["exp"], cfg["filter"][0]]
    miss = [c for c in need if c not in head]
    if miss or not qcols:
        raise SystemExit(f"{year}: missing columns {miss} / no skill questions; header starts {head[:30]}")
    df = pd.read_csv(path, usecols=need + qcols, dtype=str, keep_default_na=False)
    n_raw = len(df)
    lm = label_map(year)
    df = df[df[cfg["filter"][0]].isin(cfg["filter"][1]) & df[cfg["role"]].isin(lm)].copy()
    df["role"] = df[cfg["role"]].map(lm)
    df["yrs"] = df[cfg["exp"]].map(years_num)
    df["year"] = year
    print(f"{year}: {n_raw} raw rows, {len(df)} in scope; questions used: {qcols}")
    return df, qcols, n_raw


def build(surveys, out):
    t0 = time.time()
    frames, qcols_by_year, raw = [], {}, {}
    for year, path in surveys.items():
        df, qcols, n_raw = load_year(year, path)
        frames.append(df); qcols_by_year[year] = qcols; raw[year] = n_raw

    # ---- vocabulary and per-person skill sets, with which questions each person answered
    vocab, qof = {}, {}             # skill id -> record; skill id -> set of (year, question)
    people = []                     # (year, role, yrs, skills set, answered (year,question) set)
    for df in frames:
        year = df.year.iloc[0]
        for row in df.itertuples(index=False):
            r = row._asdict()
            sk, answered = set(), set()
            for q in qcols_by_year[year]:
                # A skill counts as "asked" for everyone in a year whose survey offered it. Leaving an optional
                # multi-select blank mostly means "none of these" (only embedded developers answer the embedded
                # question), so treating blanks as unknown would inflate tools like Raspberry Pi for every role.
                answered.add((year, q))
                v = r[q]
                if not v or v == "NA":
                    continue
                for lab in v.split(";"):
                    rec = skill_for(q, lab)
                    if rec is None:
                        continue
                    vocab.setdefault(rec["id"], rec)
                    qof.setdefault(rec["id"], set()).add((year, q))
                    sk.add(rec["id"])
            if len(sk) >= MIN_SKILLS_PER_PERSON:
                people.append((year, r["role"], r["yrs"], sk, answered))
    # a skill is "asked" of a person if they answered a question (in their year) that offers it
    def asked(p, k):
        return bool(qof[k] & p[4])

    # skill counts among people who were asked
    cnt, den = {}, {}
    for p in people:
        for k in vocab:
            if asked(p, k):
                den[k] = den.get(k, 0) + 1
                if k in p[3]:
                    cnt[k] = cnt.get(k, 0) + 1
    keep = sorted([k for k in vocab if cnt.get(k, 0) >= MIN_SKILL_COUNT and cnt[k] / den[k] >= MIN_SKILL_SHARE], key=lambda k: -cnt[k] / den[k])
    idx = {k: i for i, k in enumerate(keep)}
    role_n = {}
    for p in people:
        role_n[p[1]] = role_n.get(p[1], 0) + 1
    roles = [r for r in ROLES if role_n.get(r[0], 0) >= MIN_ROLE_N]
    dropped = [r[1] for r in ROLES if r not in roles]
    rid = [r[0] for r in roles]
    people = [p for p in people if p[1] in rid]
    N, S, R = len(people), len(keep), len(rid)
    X = np.zeros((N, S), np.float32); A = np.zeros((N, S), np.float32)
    # map (year, question) -> skill columns, to fill availability fast
    cols_by_q = {}
    for k in keep:
        for yq in qof[k]:
            cols_by_q.setdefault(yq, []).append(idx[k])
    for i, p in enumerate(people):
        for yq in p[4]:
            A[i, cols_by_q.get(yq, [])] = 1
        for k in p[3]:
            j = idx.get(k)
            if j is not None:
                X[i, j] = 1
    y = np.array([rid.index(p[1]) for p in people])
    yr = np.array([p[0] for p in people])
    early = np.array([(p[2] == p[2]) and p[2] <= EARLY_MAX_YEARS for p in people])
    print(f"people {N} ({ {yy: int((yr == yy).sum()) for yy in surveys} }); skills {S}; roles {R}; dropped {dropped}; early {int(early.sum())}")

    ids = np.arange(N)
    strat = np.array([f"{a}|{b}" for a, b in zip(y, yr)])
    tr, te = train_test_split(ids, test_size=0.2, random_state=SEED, stratify=strat)
    tr, ca = train_test_split(tr, test_size=0.125, random_state=SEED, stratify=strat[tr])
    fit = np.concatenate([tr, ca])

    # ---- 0. cross-year imputation. Some tools were only asked in one year (pandas, PyTorch: 2024; LangChain,
    # pytest: 2026), and some roles only exist in one year (AI/ML engineer: 2026). For a person who was not asked
    # about a tool, estimate the chance they use it from the tools asked in both years (languages, databases,
    # web frameworks, ...), with a logistic regression fitted on training-split people who were asked.
    col_years = [{yy for yy, _ in qof[k]} for k in keep]
    shared = np.array([j for j in range(S) if col_years[j] >= set(surveys)])
    Q = np.tile(((X[tr] * A[tr]).sum(0) / np.maximum(A[tr].sum(0), 1)).astype(np.float32), (N, 1))
    n_imp = 0
    if len(surveys) > 1 and len(shared) >= 10:
        tr_mask = np.zeros(N, bool); tr_mask[tr] = True
        for j in range(S):
            if len(col_years[j]) == len(surveys):
                continue
            src = tr_mask & (A[:, j] == 1); dst = A[:, j] == 0
            pos = int(X[src, j].sum())
            if pos < 30 or pos > src.sum() - 30 or not dst.any():
                continue
            m = LogisticRegression(C=0.5, max_iter=300).fit(X[src][:, shared], X[src, j])
            Q[dst, j] = m.predict_proba(X[dst][:, shared])[:, 1]
            n_imp += 1
    print(f"cross-year imputation: {n_imp} tools from {len(shared)} shared tools")
    imputation = {"tools": n_imp, "shared_features": int(len(shared))}
    def filled(rows):
        return X[rows] * A[rows] + (1 - A[rows]) * Q[rows]

    def profiles(rows, smooth=1.0, min_avail=15):
        Xr, Ar, yrows = X[rows], A[rows], y[rows]
        g_num = (Xr * Ar).sum(0); g_den = Ar.sum(0)
        gp = (g_num + smooth) / (g_den + 2 * smooth)
        P = np.zeros((R, S)); D = np.zeros((R, S))
        for r in range(R):
            m = yrows == r
            num = (Xr[m] * Ar[m]).sum(0); den_ = Ar[m].sum(0)
            est = Q[rows][m].mean(0) if m.any() else gp
            P[r] = np.where(den_ >= min_avail, (num + smooth * gp * 2) / (den_ + 2 * smooth), est)
            D[r] = den_
        return P, D, gp

    # ---- 1. profiles: model profiles from train only (for honest evaluation); exported profiles from train+cal
    P_tr, _, _ = profiles(tr)
    P, Dn, gp = profiles(fit)
    prior = np.bincount(y[tr], minlength=R) / len(tr)
    logprior = np.log(prior)

    def nb_logits(Pm, Xm, Am, lp):
        L1, L0 = np.log(np.clip(Pm, 1e-4, 1 - 1e-4)), np.log(np.clip(1 - Pm, 1e-4, 1))
        XA = Xm * Am
        return XA @ L1.T + (Am - XA) @ L0.T + lp

    def softmax(L, T=1.0):
        z = L / T; z = z - z.max(1, keepdims=True); e = np.exp(z); return e / e.sum(1, keepdims=True)

    # temperature for Naive Bayes on the calibration split (it is known to be overconfident)
    Lca = nb_logits(P_tr, X[ca], A[ca], logprior)
    Ts = np.exp(np.linspace(np.log(0.5), np.log(40), 80))
    def nll(T):
        p = softmax(Lca, T); return -np.mean(np.log(p[np.arange(len(ca)), y[ca]] + 1e-12))
    T = float(min(Ts, key=nll))

    def topk(prob, yy, k):
        o = np.argsort(-prob, 1)[:, :k]; return float(np.mean([yy[i] in o[i] for i in range(len(yy))]))
    def top3_by_role(prob, yy):
        o = np.argsort(-prob, 1)[:, :3]; hit = np.array([yy[i] in o[i] for i in range(len(yy))])
        return float(np.mean([hit[yy == r].mean() for r in np.unique(yy)]))
    def ece(prob, yy, bins=10):
        conf = prob.max(1); acc = prob.argmax(1) == yy; e = 0.0
        for b in range(bins):
            s = (conf > b / bins) & (conf <= (b + 1) / bins)
            if s.any(): e += s.mean() * abs(acc[s].mean() - conf[s].mean())
        return float(e)

    def coverage(Pm, Xm):
        W = Pm * (Pm >= 0.1); return (Xm @ W.T) / (W.sum(1) + 1e-9)

    # Candidate 2: logistic regression on features where a skill the person was not asked about is filled
    # with its overall share (mean imputation, no role information), so both years can train one model.
    lr = LogisticRegression(C=0.2, max_iter=1000).fit(filled(tr), y[tr])
    Lca_lr = lr.decision_function(filled(ca))
    def nll_lr(T_):
        p = softmax(Lca_lr, T_); return -np.mean(np.log(p[np.arange(len(ca)), y[ca]] + 1e-12))
    T_lr = float(min(Ts, key=nll_lr))
    lr_prior = np.log(prior)

    imp = lambda Xm, Am, Qm: Xm * Am + (1 - Am) * Qm      # Qm is ignored where everything was asked (Am = 1)

    def model_logits(kind, Pm, Xm, Am, beta, Qm=0.0):
        if kind == "nb":
            return nb_logits(Pm, Xm, Am, beta * logprior) / T
        return (lr.decision_function(imp(Xm, Am, Qm)) - (1 - beta) * lr_prior) / T_lr

    def app_scores(Pm, Xm, Am, beta, a, kind=None, Qm=0.0):
        kind = kind or best_kind
        pc = softmax(model_logits(kind, Pm, Xm, Am, beta, Qm))
        cv = coverage(Pm, Xm); cv = cv / (cv.sum(1, keepdims=True) + 1e-9)
        return a * pc + (1 - a) * cv

    def sparsify(rows, seed):
        g = np.random.default_rng(seed); Z = X[rows].copy()
        for i in range(len(Z)):
            on = np.flatnonzero(Z[i])
            if len(on) > 5:
                Z[i, g.choice(on, len(on) - g.integers(3, 6), replace=False)] = 0
        return Z
    ONES = lambda n: np.ones((n, S), np.float32)   # the app treats every unlisted skill as "not used"

    Zca = sparsify(ca, SEED + 1)
    # objective: top-3 recall averaged over roles, half on full skill lists and half on student-like 3-5 skill lists
    grid = {(k, b, a): 0.5 * top3_by_role(app_scores(P_tr, Zca, ONES(len(ca)), b, a, k), y[ca])
                       + 0.5 * top3_by_role(app_scores(P_tr, X[ca], A[ca], b, a, k, Q[ca]), y[ca])
            for k in ("nb", "lr") for b in (0.0, 0.25, 0.5, 0.75, 1.0) for a in (0.0, 0.25, 0.5, 0.75, 1.0)}
    best_kind, beta, alpha = max(grid, key=grid.get)
    print("model choice on calibration:", best_kind, beta, alpha, round(grid[(best_kind, beta, alpha)], 4),
          "| best nb", round(max(v for k, v in grid.items() if k[0] == "nb"), 4), "| best lr", round(max(v for k, v in grid.items() if k[0] == "lr"), 4))
    p_major = np.tile(prior, (len(te), 1))
    def block(name, prob, yy=None):
        yy = y[te] if yy is None else yy
        return {"model": name, "top1": round(topk(prob, yy, 1), 4), "top3": round(topk(prob, yy, 3), 4),
                "top3_per_role": round(top3_by_role(prob, yy), 4), "macro_f1": round(float(f1_score(yy, prob.argmax(1), average="macro")), 4)}
    app_te = app_scores(P_tr, X[te], A[te], beta, alpha, Qm=Q[te])
    nb_te = softmax(nb_logits(P_tr, X[te], A[te], logprior), T)
    clf_metrics = [block(f"BrightPath ranking ({'logistic regression' if best_kind == 'lr' else 'Naive Bayes'}, prior kept {beta:.2f}, blend {alpha})", app_te),
                   block("Naive Bayes (calibrated)", nb_te),
                   block("Logistic regression", lr.predict_proba(filled(te))),
                   block("Stack coverage (profile match)", coverage(P_tr, X[te])),
                   block("Most common role", p_major)]
    by_year = {yy: block("BrightPath ranking", app_te[yr[te] == yy], y[te][yr[te] == yy]) for yy in surveys}
    Zte = sparsify(te, SEED)
    sp = lambda Pr: {"top3": round(topk(Pr, y[te], 3), 4), "top3_per_role": round(top3_by_role(Pr, y[te]), 4)}
    sparse = {"app": sp(app_scores(P_tr, Zte, ONES(len(te)), beta, alpha)), "logreg": sp(lr.predict_proba(Zte)), "model": best_kind,
              "coverage": sp(coverage(P_tr, Zte)), "majority": sp(p_major), "beta": beta, "alpha": alpha}
    calib = {"model": best_kind, "temperature": round(T if best_kind == "nb" else T_lr, 3), "ece_before": round(ece(softmax(nb_logits(P_tr, X[te], A[te], logprior)), y[te]), 4),
             "ece_after": round(ece(nb_te, y[te]), 4)}
    if best_kind == "lr":
        calib.update(ece_before=round(ece(lr.predict_proba(filled(te)), y[te]), 4), ece_after=round(ece(softmax(lr.decision_function(filled(te)), T_lr), y[te]), 4))
    print("ranking:", clf_metrics[0], "| sparse:", sparse, "| calib:", calib, "| by year:", by_year)

    # ---- 3. next-skill model: within-role co-usage, counting only people asked about both skills
    K = 60
    tops, cooc = {}, {}
    for r in range(R):
        m = (y[fit] == r)
        Xr, Ar = X[fit][m], A[fit][m]
        order = [j for j in np.argsort(-P[r]) if P[r, j] >= 0.02 and (Dn[r, j] >= 15 or (y[fit] == r).sum() >= 15)][:K]
        tops[r] = order
        XA = (Xr * Ar)[:, order]; Ao = Ar[:, order]
        num = XA.T @ XA; den_ = XA.T @ Ao
        co = np.where(den_ >= 15, num / np.maximum(den_, 1), np.nan)
        cooc[r] = co

    def eval_next(rows, lam, n_max=4000):
        rng = np.random.default_rng(SEED); hits = rr = tot = 0
        for i in rows[:n_max]:
            r = y[i]; order = tops[r]; pos = {j: t for t, j in enumerate(order)}
            cols = [j for j in np.flatnonzero(X[i]) if j in pos]
            if len(cols) < 3:
                continue
            h = rng.choice(cols); have = [c for c in cols if c != h]
            pr = P[r, order]
            rows_ = [pos[c] for c in have]
            cond = np.nanmean(cooc[r][rows_], 0) if rows_ else pr
            cond = np.where(np.isnan(cond), pr, cond)
            sc = lam * cond + (1 - lam) * pr
            cand = sorted([(s, j) for s, j in zip(sc, order) if j not in have and A[i, j]], key=lambda t: -t[0])
            ranked = [j for _, j in cand]
            if h in ranked:
                k = ranked.index(h) + 1; hits += k <= 5; rr += 1 / k
            tot += 1
        return hits / max(tot, 1), rr / max(tot, 1), tot
    lam_scores = {lam: eval_next(ca, lam)[1] for lam in (0.0, 0.25, 0.5, 0.75, 1.0)}
    lam = max(lam_scores, key=lam_scores.get)
    h_m, mrr_m, n_ev = eval_next(te, lam); h_b, mrr_b, _ = eval_next(te, 0.0)
    next_metrics = {"blend": lam, "hit_at_5": round(h_m, 4), "mrr": round(mrr_m, 4), "baseline_hit_at_5": round(h_b, 4),
                    "baseline_mrr": round(mrr_b, 4), "n": n_ev, "calibration_mrr_by_blend": {str(k): round(v, 4) for k, v in lam_scores.items()}}
    print("next-skill:", next_metrics)

    # ---- 4. prerequisites (among people asked about both skills)
    Xf, Af = X[fit], A[fit]
    XA = Xf * Af
    co_num = XA.T @ XA                       # [a, b] both used
    co_den_b = XA.T @ Af                     # [b, a]: b used and asked about a  -> P(a | b) denominator
    supp = XA.sum(0) / np.maximum(Af.sum(0), 1)
    prereq = {}
    for b in range(S):
        if supp[b] < 0.01:
            continue
        c = []
        for a in range(S):
            if a == b or co_den_b[b, a] < 50 or co_den_b[a, b] < 50:
                continue
            pab = co_num[a, b] / co_den_b[b, a]           # P(a | b)
            pba = co_num[a, b] / co_den_b[a, b]           # P(b | a)
            if pab >= 0.85 and pab - supp[a] >= 0.25 and pba <= 0.6:
                c.append((pab, a))
        c.sort(reverse=True)
        if c:
            prereq[keep[b]] = [{"id": keep[a], "p": round(float(p), 3)} for p, a in c[:3]]

    # ---- 5. benchmarks
    covs = coverage(P, X)
    bench = {}
    for r in range(R):
        sel = (y == r) & early
        e = sel.sum() >= 30
        if not e:
            sel = y == r
        bench[rid[r]] = {"n": int(sel.sum()), "early": bool(e), "deciles": [round(float(np.quantile(covs[sel, r], q)), 3) for q in np.linspace(0.1, 0.9, 9)]}

    # ---- trends: same role, same skill, asked in both years
    yrs_sorted = sorted(surveys)
    def year_p(r, yy):
        m = (y == r) & (yr == yy)
        num = (X[m] * A[m]).sum(0); den_ = A[m].sum(0)
        return np.where(den_ > 0, num / np.maximum(den_, 1), np.nan), den_

    # ---- export
    os.makedirs(out, exist_ok=True)
    skills_out = []
    for k in keep:
        v = dict(vocab[k]); j = idx[k]
        v["share"] = round(float(supp[j]), 4); v["n"] = int(cnt[k]); v["years"] = sorted({yy for yy, _ in qof[k]})
        skills_out.append(v)
    roles_out = []
    for r, (id_, title, fam, labels) in enumerate(roles):
        m = y == r; me = m & early
        trend = {}
        if len(yrs_sorted) >= 2:
            p_a, d_a = year_p(r, yrs_sorted[0]); p_b, d_b = year_p(r, yrs_sorted[-1])
        prof = []
        for j in np.argsort(-P[r]):
            p = float(P[r, j])
            if p < 0.02:
                break
            if Dn[r, j] < 15 and m.sum() < 15:
                continue
            est = bool(Dn[r, j] < 15)   # no one in this role was asked about it: estimated by cross-year imputation
            lift = p / max(supp[j], 1e-9)
            tier = "core" if p >= 0.5 else "common" if p >= 0.25 else "distinctive" if (lift >= 2 and p >= 0.08) else "occasional"
            den_e = A[me][:, j].sum()
            pe = float((X[me][:, j] * A[me][:, j]).sum() / den_e) if den_e >= 30 else None
            row = {"id": keep[j], "p": round(p, 3), "lift": round(float(lift), 2), "tier": tier, "pe": None if pe is None else round(pe, 3)}
            if est:
                row["est"] = True
            qs = {q for _, q in qof[keep[j]]}
            if TRENDS_ENABLED and len(yrs_sorted) >= 2 and any(qs == c for c in COMPARABLE) and d_a[j] >= TREND_MIN_N and d_b[j] >= TREND_MIN_N:
                dlt = float(p_b[j] - p_a[j])
                pa, pb, na, nb = float(p_a[j]), float(p_b[j]), float(d_a[j]), float(d_b[j])
                pool = (pa * na + pb * nb) / (na + nb)
                se = (pool * (1 - pool) * (1 / na + 1 / nb)) ** 0.5
                z = abs(dlt) / se if se > 0 else 0.0
                if abs(dlt) >= TREND_MIN_DELTA and z >= TREND_MIN_Z:
                    row["trend"] = round(dlt, 3)
            prof.append(row)
        n_by_year = {yy: int((m & (yr == yy)).sum()) for yy in surveys}
        roles_out.append({"id": id_, "title": title, "family": fam, "survey_label": " / ".join(f"{labels[yy]} ({yy})" for yy in sorted(labels) if yy in surveys),
                          "n": int(m.sum()), "n_by_year": n_by_year, "n_early": int(me.sum()), "share": round(float(m.mean()), 4), "profile": prof,
                          "next": {"cols": [keep[j] for j in tops[r]],
                                   "co": [[None if np.isnan(x) else int(round(x * 100)) for x in row] for row in cooc[r]]}})
    # Naive Bayes as a linear model: logit_r = sum_j x_j*log(p/(1-p)) + sum_j log(1-p) + log prior
    Pc = np.clip(P, 1e-4, 1 - 1e-4)
    if best_kind == "lr":   # refit on train+cal; the app sees full skill lists, so no imputation at inference
        lr_f = LogisticRegression(C=0.2, max_iter=1000).fit(filled(fit), y[fit])
        classifier = {"kind": "logistic_regression", "skills": keep, "roles": rid, "temperature": T_lr, "alpha": alpha, "beta": beta,
                      "log_prior": [round(float(v), 4) for v in lr_prior], "cov_min_p": 0.1,
                      "intercept": [round(float(v), 4) for v in lr_f.intercept_],
                      "coef": [[round(float(v), 4) for v in row] for row in lr_f.coef_]}
    else:
        classifier = {"kind": "naive_bayes", "skills": keep, "roles": rid, "temperature": T, "alpha": alpha, "beta": beta,
                  "log_prior": [round(float(v), 4) for v in logprior], "cov_min_p": 0.1,
                  "intercept": [round(float(np.log(1 - Pc[r]).sum() + logprior[r]), 4) for r in range(R)],
                  "coef": [[round(float(v), 4) for v in np.log(Pc[r] / (1 - Pc[r]))] for r in range(R)]}
    metrics = {"classifier": clf_metrics, "by_year": by_year, "classifier_sparse_input": sparse, "calibration": calib, "next_skill": next_metrics, "imputation": imputation,
               "split": {"train": int(len(tr)), "calibration": int(len(ca)), "test": int(len(te))}}
    meta = {"source": "Stack Overflow Developer Survey " + " + ".join(sorted(surveys)), "years": sorted(surveys),
            "license": "ODbL 1.0 (data), DbCL 1.0 (contents)", "source_url": "https://survey.stackoverflow.co/",
            "rows_raw": int(sum(raw.values())), "rows_raw_by_year": raw, "people": int(N),
            "people_by_year": {yy: int((yr == yy).sum()) for yy in surveys}, "early_career": int(early.sum()),
            "early_max_years": EARLY_MAX_YEARS, "skills": S, "roles": R, "dropped_roles": dropped,
            "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "synthetic": any("synth" in os.path.basename(p) for p in surveys.values())}
    for name, obj in [("skills", skills_out), ("roles", roles_out), ("classifier", classifier), ("prereqs", prereq),
                      ("benchmarks", bench), ("metrics", metrics), ("meta", meta)]:
        with open(os.path.join(out, name + ".json"), "w") as f:
            json.dump(obj, f, separators=(",", ":"))
    print(f"wrote model to {out} in {time.time() - t0:.1f}s")
    return metrics, meta


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--survey", action="append", required=True, help="YEAR=path.csv")
    a = ap.parse_args()
    build(dict(s.split("=", 1) for s in a.survey), a.out)
