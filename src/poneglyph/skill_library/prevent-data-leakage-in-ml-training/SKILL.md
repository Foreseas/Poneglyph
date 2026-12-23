---
name: prevent-data-leakage-in-ml-training
description: "Use this when training or evaluating ML models where test scores look too good or production performance drops. Covers splitting before preprocessing, group and time-based splits, target leakage from future features, duplicate rows across splits, fitting scalers/encoders on train only with pipelines, and cross-validation choice."
metadata:
  version: "1.0.0"
  tags: "data-leakage, train-test-split, cross-validation, ml-evaluation, scikit-learn, time-series-split, feature-engineering"
  example-task: "Our churn model has 0.97 AUC in validation but 0.71 in production. Find leakage and fix the evaluation."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 19/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Prevent data leakage in ml training

## Decision table

| Situation | Do |
| --- | --- |
| Rows from the same user/patient/device | GroupKFold / GroupShuffleSplit |
| Temporal data | train on past, test on future (TimeSeriesSplit or a cutoff date) |
| Preprocessing (scaling, imputation, target encoding) | inside a Pipeline fit on training folds only |
| Features computed after the label event | remove; build features as of prediction time |

## Commands and code

```python
from sklearn.pipeline import make_pipeline
from sklearn.model_selection import GroupKFold, cross_val_score
pipe = make_pipeline(SimpleImputer(), StandardScaler(), LogisticRegression(max_iter=1000))
scores = cross_val_score(pipe, X, y, groups=df.user_id, cv=GroupKFold(n_splits=5), scoring='roc_auc')
# check duplicates across splits: pd.merge(train, test, how='inner', on=feature_cols)
```

## Pitfalls

- Target encoding or SMOTE before splitting leaks labels into validation.
- Feature selection on the full dataset is leakage too.
- Random splits on time series leak future patterns.
- If a single feature gives near-perfect accuracy, suspect leakage first.
