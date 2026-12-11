# CF-Agent

Independent competitive programming practice assistant. Python CLI for public Codeforces profile analytics, statement retrieval, AI candidate generation, and isolated C++, Kotlin and Python sample and differential checks.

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

The second command intentionally detects a wrong solution. Failed inputs, expected/actual output and seed metadata are saved under counterexamples/ (or --output). Oracle or generator errors abort rather than claiming candidate failure. Replay the same seed/count to reproduce. No automatic shrinking or oracle synthesis yet. Token comparison is unsuitable for interactive, floating-tolerance or special-judge tasks. A passing run is not an Accepted verdict.

## Scope and development

Independent practice only, never during active or virtual competitions. Explicit confirmation and a finished contest verified through public API are required. No automatic submission.

Run `python -m unittest discover -s tests -v`. Live API and Docker integration checks remain pending. Roadmap: counterexample minimization, reviewed oracle synthesis, debugging and dashboard. CI includes Docker smoke tests; live Codeforces/OpenAI checks are separate.

[Codeforces API](https://codeforces.com/apiHelp) · [OpenAI API](https://developers.openai.com/api/reference/)
