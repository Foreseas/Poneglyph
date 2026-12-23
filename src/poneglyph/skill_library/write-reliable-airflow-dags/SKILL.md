---
name: write-reliable-airflow-dags
description: "Use this when writing or debugging Apache Airflow DAGs. Covers top-level code cost in DAG files, using data intervals instead of now(), catchup and backfills, idempotent tasks, XCom size limits, retries with timeouts, pools for rate limiting, sensors in reschedule/deferrable mode, and Airflow 2 vs 3 changes."
metadata:
  version: "1.0.0"
  tags: "airflow, dags, data-orchestration, catchup, backfill, sensors, xcom"
  example-task: "Our Airflow scheduler is slow, a DAG backfilled 300 runs after a start_date change, and tasks using datetime.now() produce wrong data on reruns. Fix the DAGs."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 19/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Write reliable airflow dags

## Decision table

| Situation | Do |
| --- | --- |
| Time window for a run | {{ data_interval_start }} / {{ data_interval_end }} (or ds), never datetime.now() |
| Avoid surprise backfills | catchup=False unless needed; fixed start_date (not dynamic) |
| Waiting for external data | deferrable operators or sensors with mode='reschedule' |
| Passing data | XCom only for small metadata; large data via object storage paths |

## Commands and code

```python
@dag(schedule='@daily', start_date=pendulum.datetime(2026, 1, 1, tz='UTC'), catchup=False,
     default_args={'retries': 3, 'retry_delay': timedelta(minutes=5), 'execution_timeout': timedelta(hours=1)})
def orders():
    @task(pool='warehouse')
    def load(data_interval_start=None, data_interval_end=None):
        load_window(data_interval_start, data_interval_end)  # idempotent overwrite
    load()
orders()
```

## Pitfalls

- Top-level code (DB queries, API calls) in DAG files runs on every parse, slowing the scheduler.
- start_date=datetime.now() makes runs never trigger or behave erratically.
- A run for interval [Jan 1, Jan 2) starts after Jan 2; people expect it on Jan 1.
- Poke-mode sensors hold worker slots for hours.
