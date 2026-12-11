# CF-Agent

Independent competitive programming practice assistant. Local web dashboard and Python CLI for public Codeforces profile analytics, statement retrieval, AI candidate generation, and isolated C++, Kotlin and Python sample and differential checks.

## Web dashboard (v1.0 RC1)

After cloning the repository and installing requirements, start the local server:

```powershell
docker build -f Dockerfile.testing -t cf-agent-testing:0.2 .
python -m cf_agent.dashboard
```

Open http://127.0.0.1:8765 in your browser. Choose a completed Codeforces problem, confirm independent practice, and load its statement and official samples. If fetching the statement fails, use the manual fallback with official samples. Contest verification still uses the public API. Paste your own source or generate it with configured OpenAI credentials. Run official sample checks, then generate or paste test assets, review them, and run differential tests with bounded repair. Each execution is archived in runs/web. SQLite stores session IDs, saved drafts, execution results and training snapshots. Use Save workspace before closing or refreshing the page; successful solver/test/repair runs also save source. Resume a session from the library. Existing pre-v0.6 artifact directories remain untouched and are not automatically imported. Restoring a session does not restore contest confirmation or oracle approval. OpenAI credentials remain in the local environment, not the browser. Manual load, sample checks and reviewed stress tests with zero repairs work without OpenAI credentials; generation and model-based repair require them. Never expose this local server via a public tunnel or reverse proxy. No automatic submission.

## Personal training dashboard

Click Refresh profile with the default handle dearsaya, or enter another public handle. No credentials required. The report paginates up to 10,000 public submissions, deduplicates problem IDs and distinguishes accepted submissions from unique solved problems. It includes verdicts, rating history, recent submissions and tag-level progress. A weakness signal requires at least three distinct attempted problems, at least two unresolved, and a solve rate below 60%; overlapping tags and self-selected tasks prevent this from being a mastery assessment. If there is insufficient evidence, broad foundations are used. The target defaults to rating, median solved rating or 800 for an empty history; override it with a rating and optional exact Codeforces tag. Recommendations exclude solved IDs in retrieved history, filter to finished contests and prefer previously attempted problems and focus topics. History cap is disclosed. No submission or contest participation is performed. Data is fetched on demand; catalog cached in memory for 15 minutes. Live API connectivity depends on Codeforces.

## Quick start (PowerShell)

```powershell
git clone https://github.com/sayenooo/cf-agent.git
cd cf-agent
py -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m cf_agent profile dearsaya
.\.venv\Scripts\python -m cf_agent solve https://codeforces.com/problemset/problem/4/A --practice --prompt-only
```

No Codeforces API key required. Copy the generated prompt into ChatGPT. If the statement page is blocked, provide a UTF-8 statement file with `--statement-file problem.txt`. Contest verification still requires network access.

## Optional automatic generation

Set OPENAI_API_KEY securely in your local environment and OPENAI_MODEL to a model available to your API account. API billing is separate from ChatGPT. Never commit keys.

```powershell
.\.venv\Scripts\python -m cf_agent solve https://codeforces.com/problemset/problem/4/A --practice --language cpp
```

Candidate artifacts appear under runs/. Kotlin generation is supported with --language kotlin; C++17, Kotlin/JVM and Python 3 sample checking are supported.

## Sample checks

Install and start Docker Desktop. Build the testing image once:

```powershell
docker build -f Dockerfile.testing -t cf-agent-testing:0.2 .
.\.venv\Scripts\python -m cf_agent.check runs/4A
```

The checker compiles once per batch, runs with network disabled and no host mounts, and reports PASS, WA, TLE, RE or OLE. Compilation or infrastructure errors exit 2; failed cases exit 1. The container is resource-limited and unprivileged, not a perfect security boundary. Review code before running it. Limits are local defaults, not official judge limits.

## Differential stress testing

Supply an independently reviewed oracle and a generator that reads one integer seed from stdin and prints a valid test input. All three programs run in separate containers; results are compared by whitespace-delimited tokens.

```powershell
.\.venv\Scripts\python -m cf_agent.check --candidate examples/sum/Main.kt --oracle examples/sum/oracle.py --generator examples/sum/generator.py --count 20 --seed 42
.\.venv\Scripts\python -m cf_agent.check --candidate examples/sum/buggy.py --oracle examples/sum/oracle.py --generator examples/sum/generator.py --count 20 --seed 42
```

The second command intentionally detects a wrong solution. Failed inputs, expected/actual output and seed metadata are saved under counterexamples/ (or --output). Oracle or generator errors abort rather than claiming candidate failure. Replay the same seed/count to reproduce. See the repair workflow below for reviewed oracle synthesis and bounded shrinking. Token comparison is unsuitable for interactive, floating-tolerance or special-judge tasks. A passing run is not an Accepted verdict.

## Self-correction (v0.3)

For deterministic unique-answer practice problems only. Prepare drafts, inspect all three generated test assets, then attest review. Review is bound to exact file hashes. The oracle must match official samples and the generator must pass the reviewed validator.

```powershell
python -m cf_agent.repair prepare https://codeforces.com/problemset/problem/4/A runs/4A-repair --practice
python -m cf_agent.repair review runs/4A-repair --practice --reviewed
python -m cf_agent.repair run runs/4A-repair --practice --language kotlin --count 20 --seed 42 --repairs 2
```

Prepare and model-based repair require OPENAI_API_KEY and OPENAI_MODEL. The repair budget is capped at five revisions. Each attempt preserves source, diagnostics, counterexamples and summary. Shrinking tries smaller valid inputs, recalculates the oracle answer, and rechecks the same failure class. Reduced inputs are added to regression tests. Infrastructure and oracle errors stop the loop. Compilation failures can trigger repair. The generated validator and oracle are fallible; human review is mandatory. No guarantee of minimality, global correctness or judge acceptance. Do not use on active or virtual contests.

## Agent benchmark (v0.9)

The bundled practice-v1 manifest contains three historical beginner problems (4A, 71A, 231A), paraphrased statements and disjoint development/holdout cases. Docker fixture mode exercises the evaluation pipeline without API credentials:

```powershell
python -m cf_agent.benchmark --mode fixture --out runs/benchmark-fixture
```

For actual model evaluation, set OPENAI_API_KEY and OPENAI_MODEL locally, and run only as independent practice:

```powershell
python -m cf_agent.study --plan benchmarks/study.local.json
```

Each initial candidate is an independent request; repair decisions use only development failures. Holdout results are never sent to the model. Metrics use the combinatorial Pass@k estimator, initial compilation rate, conditional repair success, final holdout pass rate, latency and API-reported token counts. Missing usage is null; fixture scores are not AI performance. The report and individual trials are saved as JSON/Markdown, with the manifest hash and experiment settings. Infrastructure/model errors mark the experiment incomplete instead of silently counting as wrong answers. The output directory must not already exist. Public historical tasks may be memorized, local tests are finite, and three beginner tasks cannot support broad capability claims.

### Extended evaluation and dashboard

practice_v2.json contains 31 historical practice tasks across 12 curated algorithmic categories, with local foundation/intermediate difficulty labels (not Codeforces ratings). It contains authored finite tests, not judge tests. The three-task v1 remains the deterministic fixture. Run the extended model evaluation only after reviewing the manifest:

```powershell
python -m cf_agent.study --plan benchmarks/study.local.json --manifest benchmarks/practice_v2.json
python -m cf_agent.benchmark --mode fixture --out runs/benchmarks/fixture-v1
```

The dashboard's Benchmark laboratory reads completed results from runs/benchmarks. It never triggers paid requests. Each run saves ablation.json and a manifest copy. Paired analysis compares initial holdout vs final holdout of identical candidates, reports gains/regressions, additional model calls/tokens/latency, and splits by topic and difficulty. This evaluates the repair policy with development feedback, not the marginal value of all agents or a randomized controlled experiment. Public tasks can be memorized.

### Budget-controlled model comparison (v0.9)

Copy benchmarks/study.example.json to benchmarks/study.local.json. Replace placeholder model IDs and supply current standard input/output prices per million tokens from your provider, a positive USD limit and token/request limits. The example intentionally cannot execute with zero rates. Preview is free and makes no API requests. Only execute once the maximum reservation fits and you have reviewed the plan:

```powershell
python -m cf_agent.study --plan benchmarks/study.local.json
python -m cf_agent.study --plan benchmarks/study.local.json --execute --practice --out runs/studies/live-v1
```

The study verifies completed contests, uses identical trial grids, interleaves models with a fixed seed and reserves budget before every request. Calls are capped, SDK retries disabled, unknown usage retains its reservation and stops evaluation. Input reservation is a heuristic checked against request bytes plus margin, not a provider token guarantee; estimated USD is not a hard external billing limit. Rate assumptions, journal, manifest hash, raw trials and complete comparison are saved. Incomplete studies are marked and not ranked. Confidence intervals use a 95% task-cluster percentile bootstrap (5000 replicates, fixed seed); paired differences resample the same tasks. Small or degenerate samples are flagged. No live model evaluation has been run. The old unbudgeted benchmark live command now directs users to study; fixture mode remains unchanged.

## Scope and development

Independent practice only, never during active or virtual competitions. Explicit confirmation and a finished contest verified through public API are required. No automatic submission.

Run `python -m unittest discover -s tests -v`. v0.2 Docker integration passed. v0.3 adds reviewed oracle synthesis and bounded repair; live model integration remains unverified. Roadmap: live model integration evaluation, browser end-to-end verification and persistent workspace integration checks. CI includes Docker smoke tests; live Codeforces/OpenAI checks are separate.

[Codeforces API](https://codeforces.com/apiHelp) · [OpenAI API](https://developers.openai.com/api/reference/)
