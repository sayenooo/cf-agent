# CF-Agent v0.7 — Evaluation report

## Scope

Three historical Codeforces tasks: [4A](https://codeforces.com/problemset/problem/4/A), [71A](https://codeforces.com/problemset/problem/71/A), [231A](https://codeforces.com/problemset/problem/231/A). This is an engineering smoke evaluation using intentionally faulty and corrected C++17 fixtures, not an AI capability benchmark. The test inputs are independently constructed and development/holdout inputs do not overlap after token normalization.

## Observed independent local validation

The six handwritten fixture programs were compiled with g++ 14.2.0 (Debian 14.2.0-19) and run against the reconstructed bundled cases in a local execution environment. This was an independent check of the fixtures, **not** the Docker benchmark CLI or a model invocation.

| Task | Development (bad) | Holdout (bad) | Development (corrected) | Holdout (corrected) |
|---|---:|---:|---:|---:|
| 4A | 5/6 | 93/94 | 6/6 | 94/94 |
| 71A | 1/2 | 0/2 | 2/2 | 2/2 |
| 231A | 1/2 | 4/8 | 2/2 | 8/8 |

All six compiled. The three known faulty fixtures failed both splits; corrected fixtures passed all 114 cases each across their respective tasks in aggregate. The independent check took 2.08 seconds including compilation and executions; that is not model latency or Docker latency.

## Expected deterministic pipeline metrics

For two fixture candidates per task (bad then good), one scripted repair per faulty candidate, the expected Pass@1 is 0.5, Pass@2 is 1.0, conditional repair success is 3/3, final success is 6/6 and initial compilation rate is 6/6. These are deterministic expectations checked by CI, not independent AI samples or measured live-model scores.

The Docker benchmark writes config.json, trials.json, metrics.json, report.md and candidate sources. See the [CI runs](https://github.com/sayenooo/cf-agent/actions) for the actual pipeline artifacts.

## Live experiment status

Not run: no OpenAI credentials used. AI Pass@1, Pass@k, repair success, token usage and model latency remain unmeasured. Run the documented live command with a chosen model, language and budget after confirming independent practice. Public tasks may be memorized; three beginner tasks are not representative. Local tests cannot prove judge acceptance. No code was submitted to Codeforces.
