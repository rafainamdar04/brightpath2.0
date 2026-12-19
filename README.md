# BrightPath

**A data-driven career recommender for tech students.** Upload a resume, check the skills it found, and see which tech roles your stack already points to, what to learn next, and in what order. Every number comes from real survey data, and every model is tested against a baseline on people it never saw.

**Live:** https://rafainamdar04.github.io/brightpath2.0/

## What it does

1. **Reads your resume in the browser** (PDF, DOCX or text). Nothing is uploaded.
2. **Lets you fix the skill list**, and suggests skills people with your stack usually also have.
3. **Ranks about 20 tech roles** by a blend of a calibrated role classifier and your stack match.
4. **Builds a gap plan per role**: the next skills that people like you in that role use, ordered so foundations come first, each with learn, build and certify steps.
5. **Benchmarks you** against early-career people in the same role.
6. **Tracks several careers** with tick-box progress, saved in your browser.
7. **Shows jobs** from free job APIs, tagged with the same skill model, filterable by location and remote.
8. **Explains itself** on a Data and method page with the held-out metrics.

## Why it is not hard-coded

Version 1 (our B.Tech capstone team project) and the first revamp used hand-written career lists. This version learns them:

| Piece | How it is learned |
|---|---|
| Role profiles | Share of people in each role who use each tool, plus an early-career view and lift over all developers |
| Role ranking | Naive Bayes on the role profiles or logistic regression with imputed unasked skills, whichever ranks better on a calibration split; temperature-scaled, with part of each role's prior removed and blended with stack coverage. The blend weight is chosen on a calibration split with resumes cut to 3–5 skills, because students list few tools |
| Next skill | Within-role co-usage ("people in this role who use what you use also use X"), blended with popularity in the role; blend picked on the calibration split |
| Learning order | Prerequisites mined from co-usage: A comes before B when 85%+ of B's users also use A but not the reverse |
| Benchmarks | Deciles of stack coverage among early-career people per role |

Evaluation (held-out 20%): top-1 / top-3 role accuracy and macro F1 against Naive Bayes, profile matching and majority baselines; a student-like test with 3–5 skills; hide-one-skill Hit@5 and MRR for the next-skill model against a popularity baseline; calibration error before and after temperature scaling. The numbers are on the site's **Data and method** page and in `web/public/model/metrics.json`.

## Data

[Stack Overflow Annual Developer Surveys 2024 and 2026](https://survey.stackoverflow.co/), from Stack Overflow's [official archive](https://github.com/StackExchange/Survey). The two years asked about partly different tools, so every estimate counts only people who were asked about that tool; roles that exist in one year only (such as AI/ML engineer in 2026) are learned from that year, and the role pages show which tools rose or fell between the years. Licensed under the [Open Database License 1.0](https://opendatacommons.org/licenses/odbl/1-0/); contents under the [Database Contents License 1.0](https://opendatacommons.org/licenses/dbcl/1-0/). The derived model files in `web/public/model/` are shared under the same terms.

Job postings: [Remotive](https://remotive.com) and [Arbeitnow](https://www.arbeitnow.com) public APIs, refreshed daily. Most postings are remote or in Europe, so the Jobs page also links to LinkedIn, Indeed and Naukri searches for your role and city. Each posting links back to its source.

## Architecture

```
GitHub Actions                                   GitHub Pages (static)
 Train model (by hand, yearly)                            React + TypeScript app
   survey CSV ─▶ pipeline/build_model.py ─▶ web/public/model/*.json ─▶ runs the model in the browser
 Refresh jobs (daily)                               (resume parsing, ranking, gap plan,
   job APIs ─▶ pipeline/jobs.py ─▶ web/public/jobs/jobs.json   what-if, progress in localStorage)
 Deploy (on change) ─▶ tests ─▶ vite build ─▶ Pages
```

No server, no database, no paid service, and no LLM in the recommendation path.

## Run it locally

```bash
# model (uses a synthetic file if you don't have the survey CSV)
pip install -r pipeline/requirements.txt
python pipeline/synth.py data/synth.csv
python pipeline/build_model.py data/synth.csv web/public/model
python -m pytest -q pipeline/tests

# app
cd web && npm install && npm run dev
```

The synthetic file is only for development; the site shows a warning when it runs on one, and the deploy workflow refuses to ship it.

## Limits

- Survey respondents are self-selected Stack Overflow users; students and some regions are under-represented.
- The survey asks about tools, not concepts, so statistics, algorithms, testing practice and BI tools are not scored.
- Using a tool is not the same as an employer requiring it.
- The model estimates which role people with your stack hold; it cannot predict hiring.

## History

BrightPath started as a B.Tech capstone team project at NMIMS MPSTME (2025–26): an MLP plus Bi-LSTM career predictor with SHAP and LIME explanations, built with FastAPI and React. That version is in [BrightPathCareerRecommendation](https://github.com/rafainamdar04/BrightPathCareerRecommendation). This repo is the rebuild into a deployed, data-driven product.
