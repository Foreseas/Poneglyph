# Design OpenAPI descriptions that generate usable clients: result format and failure cases

## Result format

Deliver the description, generator version and contract results. Assert the exact path and bearer header, a 200 with explicit null, rejection of a missing required key, the 401 challenge and a decoded 404 problem with matching status.

## Failure cases

- If a generator collapses missing and null, inspect its generated serializer. Change the generator or use a separately tested compatible dialect. Do not silently relax the wire contract.
- For unresolved references, resolve relative paths from the referring document and verify the packaged contract in an empty directory.

## Sources

- [OpenAPI 3.1.1 specification](https://spec.openapis.org/oas/v3.1.1.html)
- [OpenAPI 3.0.4 schema rules](https://spec.openapis.org/oas/v3.0.4.html)
- [Problem Details, RFC 9457](https://www.rfc-editor.org/rfc/rfc9457.html)
- [Validation and generation CLI](https://openapi-generator.tech/docs/usage/)
