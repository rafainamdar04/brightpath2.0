"""Pulls recent tech postings from free, keyless job APIs and tags each with BrightPath skills and roles.
Runs daily in GitHub Actions. Sources: Remotive (remote jobs; link back required) and Arbeitnow. (The Muse's public API returned 404 in Dec 2026, so it is off.)
usage: python jobs.py <model_dir> <out_json>"""
import html, json, math, re, sys, time, urllib.request

UA = {"User-Agent": "BrightPath-jobs/1.0 (+https://github.com/)"}

def get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))

def strip(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()

def remotive():
    seen = set()
    for cat in ("software-dev", "data", "devops", "qa", "product", "design"):
        try:
            d = get(f"https://remotive.com/api/remote-jobs?category={cat}")
        except Exception as e:
            print("remotive", cat, e); continue
        for j in d.get("jobs", []):
            if j["id"] in seen:
                continue
            seen.add(j["id"])
            yield {"id": f"rm-{j['id']}", "title": j.get("title", ""), "company": j.get("company_name", ""),
                   "location": j.get("candidate_required_location") or "Worldwide", "remote": True, "url": j.get("url", ""),
                   "source": "Remotive", "date": (j.get("publication_date") or "")[:10], "text": strip(j.get("description", "")) + " " + " ".join(j.get("tags") or [])}
        time.sleep(2)

def arbeitnow(pages=4):
    for p in range(1, pages + 1):
        d = get(f"https://www.arbeitnow.com/api/job-board-api?page={p}")
        for j in d.get("data", []):
            yield {"id": f"an-{j['slug']}", "title": j.get("title", ""), "company": j.get("company_name", ""), "location": j.get("location", ""),
                   "remote": bool(j.get("remote")), "url": j.get("url", ""), "source": "Arbeitnow",
                   "date": time.strftime("%Y-%m-%d", time.gmtime(j.get("created_at", 0))), "text": strip(j.get("description", "")) + " " + " ".join(j.get("tags") or [])}
        time.sleep(1)

def muse(pages=5):
    for cat in ("Software Engineering", "Data and Analytics", "IT"):
        for p in range(1, pages + 1):
            try:
                d = get(f"https://www.themuse.com/api/public/jobs?category={urllib.request.quote(cat)}&page={p}")
            except Exception as e:
                print("muse", cat, p, e); break
            for j in d.get("results", []):
                locs = ", ".join(l.get("name", "") for l in j.get("locations", []))
                yield {"id": f"mu-{j['id']}", "title": j.get("name", ""), "company": (j.get("company") or {}).get("name", ""), "location": locs,
                       "remote": "remote" in locs.lower() or "flexible" in locs.lower(), "url": (j.get("refs") or {}).get("landing_page", ""),
                       "source": "The Muse", "date": (j.get("publication_date") or "")[:10], "text": strip(j.get("contents", ""))}
            time.sleep(1)

# ---- same matching rules as the web app (src/engine.ts extractSkills)
def matchers(skills):
    out = []
    for s in skills:
        pats = [re.compile(r"(^|[^A-Za-z0-9+#.])" + re.escape(a) + r"(?![A-Za-z0-9+#]|\.[A-Za-z0-9])", re.I) for a in s["aliases"]]
        pats += [re.compile(r"(^|[^A-Za-z0-9+#.])" + re.escape(a) + r"(?![A-Za-z0-9+#]|\.[A-Za-z0-9])") for a in s["exact"] if len(a) > 2]
        if pats:
            out.append((s["id"], pats))
    return out

TITLE_HINTS = [  # title words that name a survey role directly
    (r"\bdata scien|machine learning|\bml\b", "data-scientist"), (r"\bdata engineer", "data-engineer"), (r"\b(data|business|bi) analyst", "data-analyst"),
    (r"\bfront[- ]?end", "frontend"), (r"\bback[- ]?end", "backend"), (r"full[- ]?stack", "fullstack"), (r"\b(ios|android|mobile)\b", "mobile"),
    (r"devops|platform engineer", "devops"), (r"\bsre\b|site reliability", "sre"), (r"\bcloud\b", "cloud"), (r"secur", "security"),
    (r"\bqa\b|test|quality", "qa"), (r"embedded|firmware", "embedded"), (r"\bai\b|llm|genai", "ai-developer"), (r"product manager", "product-manager"),
    (r"design", "designer"), (r"\bgame", "game"), (r"database admin|\bdba\b", "dba"), (r"system admin|sysadmin", "sysadmin"),
]

def tag(jobs, model_dir):
    skills = json.load(open(f"{model_dir}/skills.json"))
    clf = json.load(open(f"{model_dir}/classifier.json"))
    roles = json.load(open(f"{model_dir}/roles.json"))
    ms = matchers(skills)
    col = {s: i for i, s in enumerate(clf["skills"])}
    out = []
    for j in jobs:
        blob = j["title"] + " " + j.pop("text", "")
        found = [sid for sid, pats in ms if any(p.search(blob) for p in pats)]
        x = [0.0] * len(col)
        for s in found:
            if s in col: x[col[s]] = 1.0
        rs = []
        if len(found) >= 2:  # too few tools says nothing about the role (and is often a non-tech job)
            beta = clf.get("beta", 1.0); lp = clf.get("log_prior") or [0.0] * len(clf["roles"])
            z = [(b + sum(w * xi for w, xi in zip(row, x))) / clf["temperature"] - (1 - beta) * l for row, b, l in zip(clf["coef"], clf["intercept"], lp)]
            mx = max(z); e = [math.exp(v - mx) for v in z]; tot = sum(e)
            pr = sorted(((v / tot, r) for v, r in zip(e, clf["roles"])), reverse=True)
            rs = [r for p, r in pr[:2] if p >= 0.15]
        for pat, r in TITLE_HINTS:
            if re.search(pat, j["title"], re.I) and r in clf["roles"] and r not in rs:
                rs.insert(0, r)
        if not rs or (len(found) < 2 and not any(re.search(p, j["title"], re.I) for p, _ in TITLE_HINTS)):
            continue
        j["skills"], j["roles"] = found[:15], rs[:3]
        out.append(j)
    return out

def main(model_dir, out):
    jobs, sources = [], []
    for name, url, fn in [("Remotive", "https://remotive.com", remotive), ("Arbeitnow", "https://www.arbeitnow.com", arbeitnow)]:
        try:
            got = list(fn()); jobs += got; sources.append({"name": name, "url": url, "count": len(got)}); print(name, len(got))
        except Exception as e:  # one source failing should not empty the feed
            print("source failed:", name, e)
    seen, uniq = set(), []
    for j in jobs:
        k = (j["title"].lower(), j["company"].lower())
        if k not in seen and j["url"].startswith("https://"):
            seen.add(k); uniq.append(j)
    tagged = tag(uniq, model_dir)
    if not tagged:
        raise SystemExit("no postings fetched; keeping the previous feed")
    json.dump({"generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "sources": sources, "jobs": tagged}, open(out, "w"), separators=(",", ":"))
    print("wrote", len(tagged), "postings")

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
