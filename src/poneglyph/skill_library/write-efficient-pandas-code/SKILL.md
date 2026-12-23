---
name: write-efficient-pandas-code
description: "Use this when pandas code is slow, uses too much memory, or produces SettingWithCopyWarning and wrong results. Covers vectorization instead of apply/iterrows, categorical and arrow dtypes, merge pitfalls (duplicated keys, validate=), copy-on-write in pandas 2/3, groupby transform, and when to switch to Polars or DuckDB."
metadata:
  version: "1.0.1"
  tags: "pandas, vectorization, dataframe, performance, copy-on-write, merge, python-data"
  example-task: "Our pandas pipeline takes 40 minutes using iterrows and merges that silently multiply rows. Speed it up and make merges safe."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Write efficient pandas code

## Decision table

| Situation | Do |
| --- | --- |
| Row loops (iterrows, apply axis=1) | vectorized column operations, np.where, np.select |
| Merges | validate='one_to_one'/'many_to_one' and indicator=True to catch row explosions |
| Repeated strings | category dtype or pyarrow strings |
| Chained assignment warnings | use .loc[mask, col] = value; pandas 3 copy-on-write makes chained assignment never work |

## Commands and code

```python
df['tier'] = np.select([df.total > 1000, df.total > 100], ['gold', 'silver'], default='basic')
out = orders.merge(customers, on='customer_id', how='left', validate='many_to_one', indicator=True)  # null keys match each other: drop them first
assert (out['_merge'] == 'both').mean() > 0.99
df['share'] = df.amount / df.groupby('customer_id').amount.transform('sum')
df = pd.read_csv(p, dtype_backend='pyarrow')
```

## Pitfalls

- Duplicate keys on the right side of a merge multiply rows silently; validate catches it.
- apply with a Python function is a loop; it is not vectorized.
- inplace=True rarely saves memory and is being discouraged.
- Datetime parsing without format= is slow and ambiguous (day/month).
