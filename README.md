# CF-Agent

Independent competitive programming practice assistant. Python CLI for public Codeforces profile analytics, statement retrieval, AI candidate generation, and isolated C++ sample checks.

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

Candidate artifacts appear under runs/. Kotlin generation is supported with --language kotlin; only C++17 sample checking is implemented.

## Sample checks

Install and start Docker Desktop, then run docker pull gcc:14. Review generated code before execution. The runner uses a resource-limited, network-disabled, unprivileged container with read-only staged inputs. Containers are not a perfect security boundary.

```powershell
.\.venv\Scripts\python -m cf_agent.check runs/4A
```

Token comparison is not suitable for interactive or special-judge tasks. Sample success is not an Accepted verdict.

## Scope and development

Independent practice only, never during active or virtual competitions. Explicit confirmation and a finished contest verified through public API are required. No automatic submission.

Run `python -m unittest discover -s tests -v`. Live API and Docker integration checks remain pending. Roadmap: Kotlin runner, differential testing, counterexample minimization, debugging and dashboard.

[Codeforces API](https://codeforces.com/apiHelp) · [OpenAI API](https://developers.openai.com/api/reference/)
