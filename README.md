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

## One-click Windows setup — no Docker required

Download [CF-Agent-Setup.cmd](https://raw.githubusercontent.com/sayenooo/cf-agent/main/CF-Agent-Setup.cmd) and double-click it. It checks Python, offers to install Python through winget if needed, checks the default WSL distribution and installs Python/C++ packages via apt if missing, downloads this repository into `%LOCALAPPDATA%\CF-Agent\app`, installs dependencies and opens the dashboard. Approve official installer prompts and enter the Ubuntu password if sudo asks. It creates a desktop shortcut for later launches; existing clones are not modified. No Docker or API credentials are installed. The WSL runner is for reviewed trusted code only. Kotlin remains an optional separate compiler.

## Windows quick start — existing clone

With Python 3 installed, run `start.cmd` (or `.\start.cmd` in PowerShell). It creates a local virtual environment, installs Python dependencies, prints environment diagnostics and opens the dashboard. Docker is optional for manual sample testing.

For WSL sample checks, install Ubuntu/WSL and its compiler tools (inside Ubuntu):

```bash
sudo apt update
sudo apt install -y python3 g++
```

In the dashboard select **WSL (trusted code only)**, choose C++17, load a finished practice problem, paste your manually reviewed source, explicitly confirm trust, and run samples. Kotlin requires an installed `kotlinc` and Java in WSL. Check environment shows availability. WSL can access your files and network and is NOT a sandbox. Never run unreviewed generated code there. Automatic repair and model evaluation still require Docker; no unsafe fallback.

CLI manual samples or stress (all supplied sources must be trusted):
```powershell
py -m cf_agent.check examples/sum --candidate examples/sum/main.cpp --backend wsl --trusted-code
```

## Docker-enabled setup (optional)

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

## Night agent (no Docker required)

Open Night agent in the dashboard. Select up to 31 bundled historical tasks, language, API model and current input/output rates per million tokens. Set a USD reservation limit, provide the key locally if not already configured, confirm independent practice and authorize paid calls. Start the queue. Closing the browser does not stop it; keep the CF-Agent server running. On Windows it requests sleep inhibition while the worker runs; shutdown, lid sleep, and server exit still interrupt it. No automatic resume after interruption, no retries, no automatic submissions or candidate execution. Generated code, explanation and budget journal are stored under runs/night; view the latest report from the UI. Keys are not written to disk. Each draft is explicitly untested. To test it, review manually and use WSL sample checks or use the Docker backend. The curated dataset is finite and the queue skips already drafted tasks in the same language.

## Cloud practice agent (computer can be off)

Open [Cloud practice agent](https://github.com/sayenooo/cf-agent/actions/workflows/cloud-practice.yml) in GitHub Actions and choose Run workflow on main. The default fixture mode needs no key and performs scripted Docker generation/repair checks in the cloud. Download the cloud-practice-report artifact after the run. For live mode, add repository Actions secret OPENAI_API_KEY and repository variable OPENAI_MODEL in Settings → Secrets and variables → Actions, choose live, enter verified current token rates and a USD limit, and explicitly authorize paid independent practice. One run handles a selected range of 1–31 curated historical tasks, with at most two repairs per task; the entire worst-case reservation must fit. Subsequent runs can use a different task offset. Docker runs on the GitHub runner, not the user's computer. No automatic Codeforces submission, rating manipulation, recurring paid schedule or automatic paid retry. Public-repository workflow artifacts may be accessible to signed-in GitHub users; never include personal data or secrets. Local holdout tests are not official judge acceptance. GitHub Actions usage and API billing are separate. The night workflow does not use a Codeforces API key.
