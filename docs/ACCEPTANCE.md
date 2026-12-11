# Engineering acceptance — release candidate

| Gate | Evidence / requirement |
|---|---|
| Core unit tests, Python and JS syntax | GitHub CI tests job |
| Dataset expected-output audit | 31 tasks / 261 authored inputs; CI independent reference check |
| C++/Kotlin sample and differential tests | CI docker-smoke |
| Repair integration | Deterministic correction in Docker; not a live AI call |
| Benchmark metrics | CI fixture assertions; not AI capability |
| Storage and recovery | Unit tests and Chromium smoke |
| Browser | New browser-smoke job, mocked contest verification |
| Live Codeforces + OpenAI | Not accepted until actual network integration is measured |
| Multi-model benchmark | Mocked pipeline only; live study not run |
| Security | Local threat model; no independent security audit |
| Publication | Manual workflow requires successful CI for exact SHA; prerelease only |

Do not promote this candidate to a stable release until the relevant unresolved gates are reviewed. No fabricated live metrics. See CI for exact current revision status.

## RC1 follow-up

Chromium installation failed on Ubuntu 26.04; the browser job now uses Ubuntu 24.04. The next run exposed a missing Save workspace DOM element; restored the button and added a static DOM contract test. A fresh complete CI is required. HTTP request framing and token comparison were hardened; the release gate now requires successful main push CI. Live API and independent sandbox security gates remain open.
