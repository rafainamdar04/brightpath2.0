import json, os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)

def test_crosswalk_ids_are_unique_for_ambiguous_names():
    from crosswalk import skill_for
    assert skill_for("LanguageHaveWorkedWith", "C")["id"] == "c-lang"
    assert skill_for("LanguageHaveWorkedWith", "Go")["exact"] == ["Go"]
    assert skill_for("NEWCollabToolsHaveWorkedWith", "Vim") is None

def test_pipeline_runs_on_two_synthetic_years():
    with tempfile.TemporaryDirectory() as d:
        a, b, out = os.path.join(d, "synth24.csv"), os.path.join(d, "synth26.csv"), os.path.join(d, "model")
        subprocess.check_call([sys.executable, os.path.join(HERE, "synth.py"), a, "6000", "2024"])
        subprocess.check_call([sys.executable, os.path.join(HERE, "synth.py"), b, "5000", "2026"])
        subprocess.check_call([sys.executable, os.path.join(HERE, "build_model.py"), out, "--survey", "2024=" + a, "--survey", "2026=" + b])
        clf = json.load(open(os.path.join(out, "classifier.json")))
        roles = json.load(open(os.path.join(out, "roles.json")))
        skills = {s["id"]: s for s in json.load(open(os.path.join(out, "skills.json")))}
        m = json.load(open(os.path.join(out, "metrics.json")))
        assert len(clf["coef"]) == len(clf["roles"]) == len(roles) and len(clf["coef"][0]) == len(clf["skills"])
        assert "ml-engineer" in clf["roles"]                      # 2026-only role
        assert skills["pandas"]["years"] == ["2024"]              # only asked in 2024
        assert skills["docker"]["years"] == ["2024", "2026"]      # 2026 spelling merged into the same skill
        top = {r["model"].split(" (")[0]: r for r in m["classifier"]}
        assert top["BrightPath ranking"]["top3_per_role"] > top["Most common role"]["top3_per_role"]
        for r in roles:
            assert all(0 <= p["p"] <= 1 for p in r["profile"])
