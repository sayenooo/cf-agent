# CF-Agent v0.8 — Extended evaluation

## Verified engineering evidence

- v0.7 fixture benchmark and metric assertions: [PASS](https://github.com/sayenooo/cf-agent/actions/runs/48845556468).
- v0.8 [unit and dataset audit job](https://github.com/sayenooo/cf-agent/actions/runs/48846677706): 49 unit tests passed; independent JavaScript reference audit reported `{"tasks":31,"count":261,"errors":[]}`.
- 31 historical practice tasks, 12 curated primary algorithmic topics, 20 foundation and 11 intermediate tasks; 58 development cases and 203 holdout cases. Difficulty is a local label, not Codeforces rating.
- Cases are authored finite inputs, not judge tests. The audit checks expected outputs against reference implementations; it is not proof of complete specification fidelity or general solution correctness.

## Paired repair ablation

For each initial generation, compare the baseline holdout result against the final holdout result after development-only feedback. Report baseline/final rates, percentage-point lift, gains, regressions, and additional model calls, latency and token usage. Group by primary topic and local difficulty. The descriptive McNemar p-value does not adjust for repeated candidates clustered within tasks.

The verified v0.7 deterministic fixture gives 3/6 baseline and 6/6 final passes: +50 percentage points, three gains, zero regressions. This is a scripted engineering check, NOT a model performance result.

## Live evaluation

No live 31-task AI benchmark has been run. All live-model scores, costs and subgroup effects remain unmeasured. The live command rechecks that contests have finished via the public Codeforces API before model requests. Use a fresh output directory and a deliberate API budget. Public problem exposure and finite tests limit conclusions. No contest submissions.

Run locally:

```
python -m cf_agent.benchmark --manifest benchmarks/practice_v2.json --mode live --practice --language kotlin --n 2 --k 2 --repairs 1 --out runs/benchmarks/live-v2
```

This configuration makes 62 initial requests and at most 62 repairs. It requires local model credentials. The web dashboard reads completed reports from runs/benchmarks without initiating paid requests.

At the time of this report, the v0.8 Docker workflow was still in progress. See linked CI for subsequent results.
