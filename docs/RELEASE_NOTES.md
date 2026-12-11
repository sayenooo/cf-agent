# CF-Agent v1.0.0-rc.1

First portfolio release candidate of a local competitive-programming practice and agent evaluation system.

- C++17 and Kotlin solution generation; Docker-based sample and differential testing.
- Reviewed oracle assets, counterexample shrinking and bounded self-correction.
- Local dashboard, public Codeforces analytics and SQLite session recovery.
- Reproducible benchmark: 31 historical tasks, 12 primary categories, 261 authored inputs.
- Paired repair ablation, model comparison, task-cluster confidence intervals and budget journal.

## Evidence and limits

The deterministic three-task fixture and independent dataset audit are engineering evidence, not live AI performance. No live model scores, latency or costs are claimed. Browser smoke uses mocked contest verification and manual input; it does not establish live connectivity. Full CI for this exact revision is required before publication.

Local-only research software. No automated Codeforces submission; independent practice only. Docker isolation is not a security guarantee. Budget reservations are local estimates, not a provider spending cap. See SECURITY.md and docs/ACCEPTANCE.md.

## Getting started

Clone the repository, install requirements, build Dockerfile.testing and run python -m cf_agent.dashboard. See README for commands. No API key is needed for manual testing or fixture benchmarks.
