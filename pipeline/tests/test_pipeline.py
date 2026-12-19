import json, os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)

def test_crosswalk_ids_are_unique_for_ambiguous_names():
    from crosswalk import skill_for
    assert skill_for("LanguageHaveWorkedWith", "C")["id"] == "c-lang"
    assert skill_for("LanguageHaveWorkedWith", "Go")["exact"] == ["Go"]
    assert skill_for("NEWCollabToolsHaveWorkedWith", "Vim") is None

def test_pipeline_runs_on_synthetic_data():
    with tempfile.TemporaryDirectory() as d:
        csv = os.path.join(d, "synth.csv"); out = os.path.join(d, "model")
        subprocess.check_call([sys.executable, os.path.join(HERE, "synth.py"), csv, "6000"])
        subprocess.check_call([sys.executable, os.path.join(HERE, "build_model.py"), csv, out])
        clf = json.load(open(os.path.join(out, "classifier.json")))
        roles = json.load(open(os.path.join(out, "roles.json")))
        m = json.load(open(os.path.join(out, "metrics.json")))
        assert len(clf["coef"]) == len(clf["roles"]) == len(roles)
        assert len(clf["coef"][0]) == len(clf["skills"])
        top = {r["model"]: r for r in m["classifier"]}
        assert top["Logistic regression"]["top3"] > top["Most common role"]["top3"]
        assert "beta" in clf and len(clf["log_prior"]) == len(clf["roles"])
        for r in roles:
            assert all(0 <= p["p"] <= 1 for p in r["profile"])
            assert len(r["next"]["co"]) == len(r["next"]["cols"])
