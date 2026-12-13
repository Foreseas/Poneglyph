# Track application errors across releases: result format and failure cases

## Result format

Return release, environment, sampling rule and redacted issue evidence. Require one group for repeated occurrences, a separate distinct failure and readable source frames. Seed a dummy secret in URL, headers, breadcrumb and error message. Check outbound payloads and stored events for absence.

## Failure cases

- If no issue arrives, inspect sampling, rate limits, delivery and the exact asset allowlist. Check stackless errors separately. If frames stay minified, match deployed Debug IDs and `debug_meta` against the uploaded artifact bundle, then send a new event.
- If sensitive data escapes, stop that flow, restrict access and follow the exposure procedure. Fix collection and regression-test the outbound payload before resuming.

## Sources

- [JavaScript SDK options and version boundaries](https://docs.sentry.io/platforms/javascript/configuration/options/)
- [Filtering events](https://docs.sentry.io/platforms/javascript/configuration/filtering/)
- [SDK fingerprinting](https://docs.sentry.io/platforms/javascript/usage/sdk-fingerprinting/)
- [CLI 4 source map commands](https://cli.sentry.dev/commands/sourcemap/)
- [Debug ID troubleshooting](https://docs.sentry.io/platforms/javascript/sourcemaps/troubleshooting_js/)
