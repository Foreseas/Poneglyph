# Background: Use curl for API debugging

## Example prompt
Debug why a POST /v1/orders webhook returns 422 and inspect response headers and timing with curl.

## Notes
curl's `-v` prints `Authorization` headers verbatim — redact them before pasting traces into bug reports or chat.

## Sources
- curl manual, Everything curl & curl(1) manpage (curl.se/docs/manpage.html)
