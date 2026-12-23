---
name: make-ml-training-reproducible
description: "Use this when ML experiments cannot be reproduced, results vary run to run, or nobody knows which data and code produced a model. Covers seeding all RNGs, deterministic GPU settings and their cost, pinning environments, data versioning (DVC, lakeFS, snapshots), experiment tracking, and recording config with artifacts."
metadata:
  version: "1.0.1"
  tags: "reproducibility, ml-experiments, random-seed, determinism, dvc, mlflow, experiment-tracking"
  example-task: "Two runs of our PyTorch training with the same config differ by 3% accuracy and we cannot recreate last month's model. Make training reproducible."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Make ml training reproducible

## Decision table

| Situation | Do |
| --- | --- |
| Randomness | seed Python, NumPy, framework, and data loader workers |
| GPU nondeterminism | torch.use_deterministic_algorithms(True) + CUBLAS_WORKSPACE_CONFIG; accept slowdown |
| Data | version datasets (DVC, table snapshots) and log the version hash |
| Tracking | log git commit, config, environment lockfile, metrics and artifacts (MLflow, W&B) |

## Commands and code

```python
import os, random, numpy as np, torch
def seed_worker(w): s = torch.initial_seed() % 2**32; np.random.seed(s); random.seed(s)
def seed_all(s):
    random.seed(s); np.random.seed(s); torch.manual_seed(s); torch.cuda.manual_seed_all(s)
os.environ['CUBLAS_WORKSPACE_CONFIG'] = ':4096:8'
torch.use_deterministic_algorithms(True)
g = torch.Generator().manual_seed(0)
DataLoader(ds, shuffle=True, generator=g, worker_init_fn=seed_worker)  # module-level function: lambdas break with spawn
```

## Pitfalls

- Results can still differ across GPU models, driver and library versions; record them.
- Report variance across several seeds instead of a single lucky run.
- Mutable data sources (live tables) make reproduction impossible without snapshots.
- Determinism flags can raise errors for ops without deterministic implementations; that is intended.
