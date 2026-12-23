---
name: configure-python-logging-correctly
description: "Use this when Python logging prints nothing, prints twice, loses exceptions, or libraries flood output. Covers logger hierarchy and propagation, configuring once at the entry point (dictConfig), never configuring in libraries, lazy % formatting, logging.exception, uvicorn/gunicorn logger integration, and JSON output."
metadata:
  version: "1.0.1"
  tags: "python-logging, logging-config, dictconfig, propagation, structured-logging, uvicorn, python"
  example-task: "Our FastAPI app logs every message twice, some module loggers print nothing, and stack traces are missing in errors. Fix logging setup."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Configure python logging correctly

## Decision table

| Situation | Do |
| --- | --- |
| Applications | configure once in main via logging.config.dictConfig |
| Libraries | logging.getLogger(__name__) and a NullHandler; never basicConfig |
| Duplicate lines | a handler on both a child and root logger with propagate=True; remove one |
| Exceptions | log.exception(...) inside except, or exc_info=True |

## Commands and code

```python
logging.config.dictConfig({
  'version': 1, 'disable_existing_loggers': False,
  'formatters': {'std': {'format': '%(asctime)s %(levelname)s %(name)s %(message)s'}},
  'handlers': {'console': {'class': 'logging.StreamHandler', 'formatter': 'std'}},
  'root': {'level': 'INFO', 'handlers': ['console']},
  'loggers': {'urllib3': {'level': 'WARNING'}, 'uvicorn.access': {'handlers': [], 'propagate': True}},
})
log.info('user %s logged in', user_id)  # lazy formatting
```

## Pitfalls

- disable_existing_loggers defaults to True in dictConfig and disables existing non-root loggers unless they or an ancestor are named in the config.
- Calling logging.info() at module import before configuration triggers basicConfig implicitly.
- f-strings in log calls format even when the level is disabled.
- Uvicorn and gunicorn install their own handlers; decide whether they propagate to root.
