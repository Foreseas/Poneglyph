# Background: Manage environment variables and .env files

## Example prompt
Refactor an app with scattered process.env calls into a validated, safe env-config module.

## Notes
The Twelve-Factor App Factor III (Config) recommends strict separation of config from code; startup schema validation prevents silent misconfiguration.

## Sources
- The Twelve-Factor App, III. Config (12factor.net/config)
- OWASP Secrets Management Cheat Sheet (cheatsheetseries.owasp.org)
