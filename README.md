# CF-Agent

**Local AI-assisted competitive programming practice & evaluation studio.**

[![CI](https://github.com/sayenooo/cf-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/sayenooo/cf-agent/actions/workflows/ci.yml)

CF-Agent combines algorithmic reasoning, isolated code testing, reviewed self-correction, personal training analytics and reproducible model evaluation. Built in Python with a lightweight browser UI, SQLite and Docker. Independent practice only; no automatic submissions.

## Engineering evidence

| Evidence | Scope |
|---|---|
| 31 historical tasks / 12 categories / 261 authored inputs | Dataset audit, not hidden judge tests |
| 3-task deterministic fixture | 3/6 initial and 6/6 corrected candidates; scripted repairs, not AI scores |
| Multi-model evaluation | Budget-controlled pipeline, mocked integration; live study not run |

**No live AI quality, latency or cost measurements are claimed.** See [evaluation report](benchmarks/REPORT_V2.md), [acceptance](docs/ACCEPTANCE.md) and current CI.

## Quick start (Windows PowerShell)

```powershell
git clone https://github.com/sayenooo/cf-agent.git
cd cf-agent
py -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
docker build -f Dockerfile.testing -t cf-agent-testing:0.2 .
.\.venv\Scripts\python -m cf_agent.dashboard
```

Open http://127.0.0.1:8765. Start Docker Desktop first. Confirm independent practice, load a completed contest problem, paste code, and run samples. Save workspace before closing; restore sessions from the library. Public profile analytics defaults to dearsaya. Manual tests and fixture benchmarks do not need OpenAI credentials; live contest verification needs network access.

## Research workflow

```powershell
python -m cf_agent.benchmark --mode fixture --out runs/benchmarks/fixture-v1
python -m unittest discover -s tests -v
node tests/audit_dataset.cjs
```

For live multi-model evaluation, copy benchmarks/study.example.json to benchmarks/study.local.json, set actual model IDs, rates and limits, and configure OPENAI_API_KEY locally. Preview first (no paid calls):

```powershell
python -m cf_agent.study --plan benchmarks/study.local.json
python -m cf_agent.study --plan benchmarks/study.local.json --execute --practice --out runs/studies/live-v1
```

The second command makes paid API calls. It requires the entire worst-case reservation to fit. Review provider rates and limits. Budget estimates are not guaranteed billing caps. The dashboard displays completed local studies; it never starts paid benchmark requests.

## Architecture and documentation

- [Architecture](docs/ARCHITECTURE.md)
- [Detailed CLI and workflows](docs/USAGE.md)
- [Engineering acceptance](docs/ACCEPTANCE.md)
- [Security and limitations](SECURITY.md)
- [Release notes](docs/RELEASE_NOTES.md)
- [Benchmark reports](benchmarks/REPORT.md)

## Status

v1.0.0-rc.1 is a release candidate, not production-ready software. Local evaluation is not an Accepted verdict. Historical problems may have appeared in model training. The Docker runner is not a hardened security boundary; review code and use an isolated disposable environment. No live model experiment has been executed. Do not use during active or virtual contests.
