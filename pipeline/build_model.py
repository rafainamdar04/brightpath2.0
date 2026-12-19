"""BrightPath model pipeline.

Learns everything the app recommends from the Stack Overflow Developer Survey 2024 (ODbL 1.0):
  1. role profiles      P(skill | role), lift, early-career profile, learned tiers
  2. role classifier    multinomial logistic regression, skills -> role, temperature-calibrated
  3. next-skill model   within-role co-occurrence blended with role popularity (blend chosen on a calibration split)
  4. prerequisites      asymmetric implications mined from co-usage (A almost always present when B is)
  5. benchmarks         where early-career people in each role sit on stack coverage (deciles)
and evaluates each against simple baselines on held-out respondents.

usage: python build_model.py <results.csv> <out_dir> [--year 2024]
"""
import argparse, json, math, os, sys, time, warnings
warnings.filterwarnings("ignore", category=FutureWarning)
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.naive_bayes import BernoulliNB
from sklearn.metrics import f1_score

sys.path.insert(0, os.path.dirname(__file__))
from crosswalk import QUESTIONS, skill_for
from roles import ROLES, LABEL_TO_ROLE

KEEP_BRANCH = {"I am a developer by profession", "I am not primarily a developer, but I write code sometimes as part of my work/studies"}
MIN_SKILL_SHARE = 0.003      # a skill must be used by >= 0.3% of the population
MIN_SKILL_COUNT = 30
MIN_ROLE_N = 100
MIN_SKILLS_PER_PERSON = 2
EARLY_MAX_YEARS = 3          # "early career" = up to 3 years of professional coding
SEED = 42


def years(v):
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


def load(path):
    head = pd.read_csv(path, nrows=0).columns.tolist()
    need = ["ResponseId", "MainBranch", "DevType", "YearsCodePro"]
    missing = [c for c in need + ["LanguageHaveWorkedWith"] if c not in head]
    if missing:
        raise SystemExit(f"survey file is missing columns {missing}; got {head[:40]}")
    qcols = [q for q in QUESTIONS if q in head]
    skipped = [q for q in QUESTIONS if q not in head]
    if skipped:
        print("warning: questions not in file, skipped:", skipped)
    df = pd.read_csv(path, usecols=need + qcols, dtype=str, keep_default_na=False)
    return df, qcols


def build(path, out, year):
    t0 = time.time()
    df, qcols = load(path)
    n_raw = len(df)
    df = df[df.MainBranch.isin(KEEP_BRANCH) & df.DevType.isin(LABEL_TO_ROLE)].copy()
    print(f"rows: {n_raw} raw, {len(df)} in scope (working, in a recommended role)")

    # ---- vocabulary from the survey's own answers
    vocab, rows = {}, []
    for q in qcols:
        for cell in df[q].values:
            pass
    sets = []
    for _, r in df.iterrows():
        s = set()
        for q in qcols:
            v = r[q]
            if not v or v == "NA":
                continue
            for lab in v.split(";"):
                rec = skill_for(q, lab)
                if rec is None:
                    continue
                vocab.setdefault(rec["id"], rec)
                s.add(rec["id"])
        sets.append(s)
    df["skills"] = sets
    df["n_sk"] = df.skills.map(len)
    df = df[df.n_sk >= MIN_SKILLS_PER_PERSON].copy()
    df["yrs"] = df.YearsCodePro.map(years)
    df["role"] = df.DevType.map(lambda l: LABEL_TO_ROLE[l][1])

    counts = {}
    for s in df.skills:
        for k in s:
            counts[k] = counts.get(k, 0) + 1
    N = len(df)
    keep = sorted([k for k, c in counts.items() if c >= max(MIN_SKILL_COUNT, MIN_SKILL_SHARE * N)], key=lambda k: -counts[k])
    idx = {k: i for i, k in enumerate(keep)}
    X = np.zeros((N, len(keep)), dtype=np.float32)
    for i, s in enumerate(df.skills.values):
        for k in s:
            j = idx.get(k)
            if j is not None:
                X[i, j] = 1

    role_n = df.role.value_counts()
    roles = [r for r in ROLES if role_n.get(r[1], 0) >= MIN_ROLE_N]
    dropped_roles = [r[2] for r in ROLES if r not in roles]
    rid = [r[1] for r in roles]
    m = df.role.isin(rid).values
    df, X = df[m].copy(), X[m]
    N = len(df)
    y = np.array([rid.index(r) for r in df.role.values])
    early = (df.yrs <= EARLY_MAX_YEARS).values
    print(f"people: {N}; skills: {len(keep)}; roles: {len(rid)} (dropped for small n: {dropped_roles}); early-career: {early.sum()}")

    base = X.mean(0)

    # ---- split: train / calibration / test (stratified)
    ids = np.arange(N)
    tr, te = train_test_split(ids, test_size=0.2, random_state=SEED, stratify=y)
    tr, ca = train_test_split(tr, test_size=0.125, random_state=SEED, stratify=y[tr])

    # ---- 1. role profiles (learned on train+cal so the test set stays unseen)
    fit_ids = np.concatenate([tr, ca])
    Xf, yf = X[fit_ids], y[fit_ids]
    P = np.zeros((len(rid), len(keep)))
    for r in range(len(rid)):
        P[r] = Xf[yf == r].mean(0)

    # ---- 2. classifier
    # Class-balanced weights: a recommender should say which role your stack resembles,
    # not echo that most respondents are full-stack. Unweighted is kept as a comparison row.
    best = None
    for C in (0.05, 0.2, 1.0):
        clf = LogisticRegression(C=C, max_iter=800, class_weight="balanced")
        clf.fit(X[tr], y[tr])
        f1c = f1_score(y[ca], clf.predict(X[ca]), average="macro")
        print(f"  C={C}: calibration macro-F1 {f1c:.4f}")
        if best is None or f1c > best[0]:
            best = (f1c, C, clf)
    _, C, clf = best
    clf_unw = LogisticRegression(C=C, max_iter=800).fit(X[tr], y[tr])
    # temperature scaling on the calibration split
    logits_ca = clf.decision_function(X[ca])
    Ts = np.linspace(0.5, 3.0, 51)
    def nll(T, L, yy):
        z = L / T; z = z - z.max(1, keepdims=True); p = np.exp(z); p /= p.sum(1, keepdims=True)
        return -np.mean(np.log(p[np.arange(len(yy)), yy] + 1e-12))
    T = float(min(Ts, key=lambda t: nll(t, logits_ca, y[ca])))

    def softmax(L, T=1.0):
        z = L / T; z = z - z.max(1, keepdims=True); p = np.exp(z); return p / p.sum(1, keepdims=True)

    def topk(prob, yy, k):
        o = np.argsort(-prob, 1)[:, :k]
        return float(np.mean([yy[i] in o[i] for i in range(len(yy))]))

    def ece(prob, yy, bins=10):
        conf = prob.max(1); pred = prob.argmax(1); acc = (pred == yy)
        e = 0.0
        for b in range(bins):
            sel = (conf > b / bins) & (conf <= (b + 1) / bins)
            if sel.any():
                e += sel.mean() * abs(acc[sel].mean() - conf[sel].mean())
        return float(e)

    Lte = clf.decision_function(X[te])
    p_raw, p_cal = softmax(Lte), softmax(Lte, T)
    prior = np.bincount(y[tr], minlength=len(rid)) / len(tr)
    p_major = np.tile(prior, (len(te), 1))
    nb = BernoulliNB().fit(X[tr], y[tr]); p_nb = nb.predict_proba(X[te])
    # profile-matching baseline: rank roles by how much of each role's stack you cover
    def coverage_scores(Xs):
        W = P * (P >= 0.1)
        return (Xs @ W.T) / (W.sum(1) + 1e-9)
    p_cov = coverage_scores(X[te])

    def block(name, prob):
        return {"model": name, "top1": round(topk(prob, y[te], 1), 4), "top3": round(topk(prob, y[te], 3), 4),
                "macro_f1": round(float(f1_score(y[te], prob.argmax(1), average="macro")), 4)}
    from sklearn.metrics import balanced_accuracy_score
    def block(name, prob):
        return {"model": name, "top1": round(topk(prob, y[te], 1), 4), "top3": round(topk(prob, y[te], 3), 4),
                "macro_f1": round(float(f1_score(y[te], prob.argmax(1), average="macro")), 4),
                "balanced_acc": round(float(balanced_accuracy_score(y[te], prob.argmax(1))), 4)}
    clf_metrics = [block("Logistic regression, class-balanced (BrightPath)", p_cal), block("Logistic regression, unweighted", clf_unw.predict_proba(X[te])), block("Naive Bayes", p_nb),
                   block("Stack coverage (profile match)", p_cov), block("Most common role", p_major)]
    # students list few skills: re-test with 3-5 random skills per person
    rng = np.random.default_rng(SEED)
    Xs = X[te].copy()
    for i in range(len(Xs)):
        on = np.flatnonzero(Xs[i])
        if len(on) > 5:
            k = rng.integers(3, 6)
            off = rng.choice(on, len(on) - k, replace=False); Xs[i, off] = 0
    sparse = {"logreg_top3": round(topk(softmax(clf.decision_function(Xs), T), y[te], 3), 4),
              "coverage_top3": round(topk(coverage_scores(Xs), y[te], 3), 4),
              "majority_top3": round(topk(p_major, y[te], 3), 4)}
    # ---- ranking used by the app: blend of calibrated probability and stack coverage.
    # The blend weight is chosen on the calibration split with students' short skill lists simulated.
    def sparsify(Xm, seed):
        g = np.random.default_rng(seed); Z = Xm.copy()
        for i in range(len(Z)):
            on = np.flatnonzero(Z[i])
            if len(on) > 5:
                k = g.integers(3, 6); Z[i, g.choice(on, len(on) - k, replace=False)] = 0
        return Z
    def blend_scores(Xm, a):
        pc = softmax(clf.decision_function(Xm), T)
        cv = coverage_scores(Xm); cv = cv / (cv.sum(1, keepdims=True) + 1e-9)
        return a * pc + (1 - a) * cv
    Xca_s = sparsify(X[ca], SEED + 1)
    blend_cal = {a: topk(blend_scores(Xca_s, a), y[ca], 3) for a in (0.0, 0.25, 0.5, 0.75, 1.0)}
    alpha = max(blend_cal, key=blend_cal.get)
    sparse["blend_top3"] = round(topk(blend_scores(Xs, alpha), y[te], 3), 4)
    sparse["blend_alpha"] = alpha
    clf_metrics.insert(1, block(f"Blend used in app (a={alpha})", blend_scores(X[te], alpha)))
    calib = {"temperature": round(T, 3), "ece_before": round(ece(p_raw, y[te]), 4), "ece_after": round(ece(p_cal, y[te]), 4)}
    print("classifier:", clf_metrics[0], "| sparse:", sparse, "| calib:", calib)

    # ---- 3. next-skill model: within-role co-occurrence
    K = 60
    cooc = {}
    tops = {}
    for r in range(len(rid)):
        order = [j for j in np.argsort(-P[r]) if P[r, j] >= 0.02][:K]
        tops[r] = order
        Xr = Xf[yf == r][:, order]
        cnt = Xr.sum(0)
        co = (Xr.T @ Xr) / np.maximum(cnt[:, None], 1)       # co[a, b] = P(b | a, role)
        co[cnt < 15] = np.nan                                 # too few people to say
        cooc[r] = co

    def nxt_scores(r, have_cols, lam):
        order = tops[r]
        pos = {j: i for i, j in enumerate(order)}
        pr = P[r, order]
        rows_ = [pos[j] for j in have_cols if j in pos]
        if rows_:
            cond = np.nanmean(cooc[r][rows_], 0)
            cond = np.where(np.isnan(cond), pr, cond)
        else:
            cond = pr
        sc = lam * cond + (1 - lam) * pr
        return order, sc

    def eval_next(ids_, lam, n_max=4000):
        hits, rr, tot = 0, 0.0, 0
        r_ = np.random.default_rng(SEED)
        for i in ids_[:n_max]:
            r = y[i]
            cols = [j for j in np.flatnonzero(X[i]) if j in set(tops[r])]
            if len(cols) < 3:
                continue
            h = r_.choice(cols)
            have = [c for c in cols if c != h] + [j for j in np.flatnonzero(X[i]) if j not in set(tops[r])]
            order, sc = nxt_scores(r, have, lam)
            cand = [(s, j) for s, j in zip(sc, order) if j not in have]
            cand.sort(key=lambda t: -t[0])
            ranked = [j for _, j in cand]
            if h in ranked:
                p_ = ranked.index(h) + 1
                hits += p_ <= 5; rr += 1.0 / p_
            tot += 1
        return hits / max(tot, 1), rr / max(tot, 1), tot

    lam_scores = {lam: eval_next(ca, lam)[1] for lam in (0.0, 0.25, 0.5, 0.75, 1.0)}
    lam = max(lam_scores, key=lam_scores.get)
    h_m, mrr_m, n_ev = eval_next(te, lam)
    h_b, mrr_b, _ = eval_next(te, 0.0)
    next_metrics = {"blend": lam, "hit_at_5": round(h_m, 4), "mrr": round(mrr_m, 4), "baseline_hit_at_5": round(h_b, 4),
                    "baseline_mrr": round(mrr_b, 4), "n": n_ev, "calibration_mrr_by_blend": {str(k): round(v, 4) for k, v in lam_scores.items()}}
    print("next-skill:", next_metrics)

    # ---- 4. prerequisites mined from co-usage (whole fit population)
    sup = Xf.mean(0)
    cnt = Xf.sum(0)
    co_all = (Xf.T @ Xf)
    prereq = {}
    for b in range(len(keep)):
        if sup[b] < 0.01:
            continue
        cands = []
        for a in range(len(keep)):
            if a == b:
                continue
            pab = co_all[a, b] / cnt[b]          # P(a | b)
            pba = co_all[a, b] / max(cnt[a], 1)  # P(b | a)
            if pab >= 0.85 and pab - sup[a] >= 0.25 and pba <= 0.6:
                cands.append((pab, a))
        cands.sort(reverse=True)
        if cands:
            prereq[keep[b]] = [{"id": keep[a], "p": round(float(p), 3)} for p, a in cands[:3]]

    # ---- 5. coverage benchmarks among early-career people per role
    W = P * (P >= 0.1)
    covs_all = (X @ W.T) / (W.sum(1) + 1e-9)
    bench = {}
    for r in range(len(rid)):
        sel = (y == r) & early
        if sel.sum() < 30:
            sel = (y == r)
        bench[rid[r]] = {"n": int(sel.sum()), "early": bool(((y == r) & early).sum() >= 30),
                         "deciles": [round(float(np.quantile(covs_all[sel, r], q)), 3) for q in np.linspace(0.1, 0.9, 9)]}

    # ---- export
    os.makedirs(out, exist_ok=True)
    skills_out = []
    for k in keep:
        v = dict(vocab[k]); v["share"] = round(float(base[idx[k]]), 4); v["n"] = int(counts[k])
        skills_out.append(v)
    roles_out = []
    for r, (lab, id_, title, fam) in enumerate(roles):
        nr = int((y == r).sum()); ne = int(((y == r) & early).sum())
        prof = []
        for j in np.argsort(-P[r]):
            p = float(P[r, j])
            if p < 0.02:
                break
            lift = p / max(base[j], 1e-9)
            tier = "core" if p >= 0.5 else "common" if p >= 0.25 else "distinctive" if (lift >= 2 and p >= 0.08) else "occasional"
            pe = float(X[(y == r) & early][:, j].mean()) if ne >= 30 else None
            prof.append({"id": keep[j], "p": round(p, 3), "lift": round(float(lift), 2), "tier": tier,
                         "pe": None if pe is None else round(pe, 3)})
        co = cooc[r]
        roles_out.append({"id": id_, "title": title, "family": fam, "survey_label": lab, "n": nr, "n_early": ne,
                          "share": round(nr / N, 4), "profile": prof,
                          "next": {"cols": [keep[j] for j in tops[r]],
                                   "co": [[None if np.isnan(x) else int(round(x * 100)) for x in row] for row in co]}})
    classifier = {"skills": keep, "roles": rid, "temperature": T, "C": C, "alpha": alpha, "cov_min_p": 0.1,
                  "intercept": [round(float(v), 4) for v in clf.intercept_],
                  "coef": [[round(float(v), 4) for v in row] for row in clf.coef_]}
    metrics = {"classifier": clf_metrics, "classifier_sparse_input": sparse, "calibration": calib, "next_skill": next_metrics,
               "split": {"train": int(len(tr)), "calibration": int(len(ca)), "test": int(len(te))}}
    meta = {"source": f"Stack Overflow Developer Survey {year}", "license": "ODbL 1.0 (data), DbCL 1.0 (contents)",
            "source_url": "https://survey.stackoverflow.co/", "rows_raw": int(n_raw), "people": int(N), "early_career": int(early.sum()),
            "early_max_years": EARLY_MAX_YEARS, "skills": len(keep), "roles": len(rid), "dropped_roles": dropped_roles,
            "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "synthetic": "synth" in os.path.basename(path)}
    for name, obj in [("skills", skills_out), ("roles", roles_out), ("classifier", classifier), ("prereqs", prereq),
                      ("benchmarks", bench), ("metrics", metrics), ("meta", meta)]:
        with open(os.path.join(out, name + ".json"), "w") as f:
            json.dump(obj, f, separators=(",", ":"))
    print(f"wrote model to {out} in {time.time() - t0:.1f}s")
    return metrics, meta


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("csv"); ap.add_argument("out"); ap.add_argument("--year", default="2024")
    a = ap.parse_args()
    build(a.csv, a.out, a.year)
