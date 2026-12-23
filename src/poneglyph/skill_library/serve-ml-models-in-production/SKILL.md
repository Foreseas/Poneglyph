---
name: serve-ml-models-in-production
description: "Use this when deploying trained models behind an API or batch job. Covers model artifact versioning, matching training and serving preprocessing, dynamic batching, CPU/GPU sizing, timeouts, input validation, shadow and canary deployments, and logging predictions for monitoring."
metadata:
  version: "1.0.1"
  tags: "model-serving, mlops, inference, batching, model-registry, canary, onnx"
  example-task: "We pickle a scikit-learn model and load it in a Flask app; predictions differ from the notebook and latency spikes under load. Productionize serving."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 19/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Serve ml models in production

## Decision table

| Situation | Do |
| --- | --- |
| Preprocessing parity | ship one pipeline artifact (sklearn Pipeline, saved transform graph) used in both training and serving |
| Versioning | model registry with immutable versions; log model version with each prediction |
| GPU models with many small requests | dynamic batching (Triton, vLLM for LLMs; TorchServe is no longer maintained) |
| Rollout | shadow traffic, then canary with metric comparison |

## Commands and code

```python
import joblib
pipe = joblib.load('models/churn-1.4.2.joblib')  # Pipeline incl. preprocessing
class In(BaseModel):
    tenure_months: int = Field(ge=0, le=600)
    plan: Literal['basic', 'pro']
@app.post('/predict')
def predict(x: In): return {'p': float(pipe.predict_proba(pd.DataFrame([x.model_dump()]))[0, 1]), 'model': '1.4.2'}
```

## Pitfalls

- Pickle/joblib artifacts depend on library versions and execute code when loaded; pin versions and load only trusted files (or use ONNX/safetensors).
- Feature order and dtypes must match training exactly; pass named columns.
- Python GIL limits CPU inference concurrency in one process; use multiple workers.
- Without logged inputs and predictions you cannot detect drift or debug.
