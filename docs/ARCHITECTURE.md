# Architecture

```mermaid
flowchart TD
  UI[Local Web Dashboard] --> W[Workspace API]
  W --> S[SQLite and artifact files]
  W --> CF[Public Codeforces API]
  W --> A[Solver and reviewed repair]
  A --> M[Optional OpenAI API]
  A --> T[Docker Testing Engine]
  E[Benchmark CLI] --> T
  E --> R[Development and holdout results]
  B[Budgeted Study CLI] --> E
  B --> M
  R --> P[Paired analysis and bootstrap]
  P --> UI
```

The dashboard owns session state and stores source and execution records locally. All generated executable code goes through the Docker runner. Practice verification is required before solver actions. The study CLI is separate from the dashboard: explicit execution, budget reservation, finished contest verification and fresh output directory are mandatory. Completed artifacts are read-only from the report UI. Holdout cases are excluded from model feedback. The benchmark uses finite authored tests, not official hidden judge tests.
