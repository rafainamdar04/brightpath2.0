"""Builds the app's learning content (docs links, certifications, project ideas) from the v2 editorial files,
re-keyed to survey skill ids. This content is suggestions for HOW to close a gap; it never affects the ranking."""
import json, os, sys
here = os.path.dirname(__file__)
sys.path.insert(0, here)
C = os.path.join(here, "content")

BAD = {"computer-vision", "embedded-systems", "cloud-storage-and-serverless", "infrastructure-as-code", "mlops", "android"}
CAREER_TO_ROLE = {  # v2 editorial career -> survey role, for reusing project briefs
    "software-engineer": "backend", "backend-engineer": "backend", "python-developer": "backend", "java-developer": "backend",
    "dotnet-developer": "desktop-enterprise", "frontend-developer": "frontend", "fullstack-developer": "fullstack",
    "web-designer-developer": "designer", "android-developer": "mobile", "ios-developer": "mobile", "cross-platform-mobile": "mobile",
    "game-developer": "game", "data-analyst": "data-analyst", "bi-developer": "data-analyst", "data-scientist": "data-scientist",
    "product-analyst": "data-analyst", "data-engineer": "data-engineer", "ml-engineer": "ml-engineer", "ai-engineer": "ai-developer",
    "nlp-engineer": "ai-developer", "devops-engineer": "devops", "cloud-engineer": "cloud", "sre": "sre", "platform-engineer": "devops",
    "systems-administrator": "sysadmin", "network-engineer": "sysadmin", "security-analyst": "security", "penetration-tester": "security",
    "qa-engineer": "qa", "sdet": "qa", "database-administrator": "dba", "embedded-engineer": "embedded", "product-manager": "product-manager",
    "ux-designer": "designer", "it-support": "support", "business-analyst": "data-analyst", "blockchain-developer": "blockchain",
    "technical-writer": None, "analytics-engineer": "data-engineer", "dba": "dba", "cv-engineer": "ml-engineer", "sysadmin": "sysadmin",
    "pentester": "security", "appsec-engineer": "security", "cloud-security": "security", "qa-automation": "qa", "qa-tester": "qa",
    "technical-pm": "product-manager", "solutions-architect": "solutions-engineer", "mlops-engineer": "ml-engineer",
}

def main(out):
    vocab = json.load(open(os.path.join(C, "survey_vocab_2024.json")))
    from crosswalk import skill_for
    Q26 = {"Languages": "LanguagesHaveWorkedWith", "CodeTest": "CodeTestHaveWorkedWith", "Databases": "DatabasesHaveWorkedWith",
           "CloudPlat": "CloudPlatHaveWorkedWith", "WebFramework": "WebFrameworkHaveWorkedWith", "DevIDE": "DevIDEHaveWorkedWith",
           "SecOps": "SecOpsHaveWorkedWith", "AIOrch": "AIOrchHaveWorkedWith", "AIObs": "AIObsHaveWorkedWith"}
    have = {v["id"] for v in vocab}
    for q, labs in json.load(open(os.path.join(C, "survey_labels_2026.json"))).items():
        for lab in labs:
            r = skill_for(Q26[q], lab)
            if r and r["id"] not in have:
                vocab.append(r); have.add(r["id"])
    names = {}
    for r in vocab:
        for a in [r["name"].lower()] + r["aliases"] + [e.lower() for e in r["exact"]]:
            names.setdefault(a, r["id"])
    v2 = json.load(open(os.path.join(C, "v2_skills.json")))
    m = {}
    for s in v2:
        if s["id"] in BAD:
            continue
        for a in [s["name"].lower()] + s["aliases"]:
            if a in names:
                m[s["id"]] = names[a]; break
    res = json.load(open(os.path.join(C, "v2_resources.json")))
    docs, certs = {}, {}
    for k, v in res["docs"].items():
        if k in m and m[k] not in docs:
            docs[m[k]] = v
    for k, v in res["certs"].items():
        if k in m:
            certs.setdefault(m[k], []).extend(x for x in v if x not in certs.get(m[k], []))
    projects = {}
    careers = json.load(open(os.path.join(C, "v2_careers.json")))
    unknown = []
    for c in careers:
        role = CAREER_TO_ROLE.get(c["id"], "?")
        if role == "?":
            unknown.append(c["id"]); continue
        if role is None:
            continue
        for p in c["projects"]:
            sk = sorted({m[s] for s in p["skills"] if s in m})
            projects.setdefault(role, []).append({"title": p["title"], "brief": p["brief"], "skills": sk})
    from crosswalk import NOT_A_GOAL
    json.dump({"docs": docs, "certs": certs, "projects": projects, "not_goal": sorted(NOT_A_GOAL)}, open(out, "w"), separators=(",", ":"))
    print(f"docs {len(docs)}, certs {len(certs)}, project roles {len(projects)}; careers not mapped: {unknown}")

if __name__ == "__main__":
    main(sys.argv[1])
