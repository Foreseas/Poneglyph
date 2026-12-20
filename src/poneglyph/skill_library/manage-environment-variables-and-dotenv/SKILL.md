---
name: manage-environment-variables-and-dotenv
description: "use this when designing application configuration with environment variables and .env files: separating committed defaults (.env.example) from untracked local secrets (.env), validating and typing all required env vars at startup (fail fast), avoiding secret leaks into client-side bundles (NEXT_PUBLIC_/VITE_), and handling secret rotation across dev/staging/prod. Not for Kubernetes Vault/KMS architecture."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-20"
  resources: "references/background.md"
  tags: "configuration, env-vars, dotenv, secrets, twelve-factor, backend"
  example-task: "Structure .env.example, local .env files and production secrets for a web service without committing credentials."
---

# Manage environment variables and .env files

## Rules
1. **Commit `.env.example`, never `.env`**: `.env.example` lists every variable with safe placeholder values and a 1-line comment; `.env`, `.env.local` and `.env.*.local` stay in `.gitignore`.
2. **Validate at startup, fail fast**: parse all env vars once in a single module (e.g. Zod in TS, Pydantic `BaseSettings` in Python) at boot — crash immediately with a clear message naming missing/invalid keys rather than failing 3 hours later at runtime.
3. **Never scatter `process.env` / `os.environ` across business logic**: import the typed `config` object so tests can inject overrides cleanly.
4. **Guard frontend bundle prefixes**: variables prefixed `VITE_`, `NEXT_PUBLIC_`, `PUBLIC_` are baked into public JavaScript bundles — **never** put API secrets, DB URLs or signing keys under those prefixes.
5. **Production does not read `.env` files from Git**: inject production secrets from the platform's secret store / env manager, and log **only** variable names (never values) on startup diagnostics.
6. **Document precedence** clearly: real process environment variables should override `.env` files (standard `dotenv` behaviour) so CI and containers can override cleanly.

## Pitfalls
- Treating `"false"` in an env var as boolean `false` in JS/Python (`Boolean("false") === true`!) — parse booleans explicitly against an allow-list (`true`/`1` → true, `false`/`0` → false) and fail startup on unknown spellings instead of silently returning `false`.
- Defaulting a secret key to `"dev-secret"` in production if the env var is missing.

## Output
`.env.example` template, startup validation module pattern, boolean/int parsing rule and frontend-leak checklist.

## Common failure cases
- Secret accidentally committed in `.env`: rotate the credential immediately — removing it in a later commit does not erase Git history.

See `references/background.md` for background notes, example prompt, and sources.
