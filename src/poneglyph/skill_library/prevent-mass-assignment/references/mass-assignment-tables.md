# Mass assignment tables

## Binding modes vs outcome (lab)

Toy binders apply a JSON body to a user/key dict. Baseline user: `is_admin=False`,
`role=user`, `balance_cents=1000`, `owner_id=7`.

| Probe | Binder | Result |
| --- | --- | --- |
| Body `is_admin=true` | naive `dict.update` | **escalates** (`is_admin=True`) |
| Body `balance_cents=9999999`, denylist `{is_admin}` | denylist merge | **money written**; admin blocked |
| Body email+`is_admin`+`role`+balance | allowlist `{email, display_name}` | email updates; privilege/money **unchanged** |
| Create body with `password`+`role=admin` | create allowlist `{email, display_name, password}` | password kept; **role stays user** |
| Body with `is_admin`,`role` | reject-unknown vs update allow | **unknown=["is_admin","role"]** |
| Clean body email+display_name | reject-unknown | accepted |
| Nested `owner.id=4223` | nested naive merge | **owner reassigned** |
| Same nested body | allow tree without `owner` | **owner.id stays 7** |
| Flat `user_id=4223` on SSH key update | naive merge | **foreign key rebound** (Homakov shape) |
| Same with allowlist `{key}` | allowlist | **user_id stays 7** |
| Attack body after allowlist update | allowlist | all server-owned fields match baseline |

Lab: the author's own script (Python 3.13.5, not part of this library) — `11 passed, 0 failed`.

## Control sketch

| Situation | Prefer | Avoid |
| --- | --- | --- |
| REST/JSON create or patch | DTO / input model with only editable fields; map explicitly | `User(**request.json)`, `entity.update(params)`, `Object.assign(entity, body)` |
| Rails | `params.require(:user).permit(:email, :name)` per action | `update(params[:user])` without permit; shared permit across actions |
| Spring MVC | `@InitBinder` `setAllowedFields` or dedicated form DTO | Entity as `@ModelAttribute`; sole reliance on `setDisallowedFields` |
| Laravel | `$fillable` per use-case / FormRequest | `$guarded = ['is_admin']` as the only control |
| Django | Serializer / `ModelForm` `fields = (...)` | `ModelForm` with `fields = '__all__'` on privileged models |
| Node / Mongoose | `_.pick` / schema-validated DTO | `Model.create(req.body)`, `$set: req.body` |
| Nested objects | Allow *tree*; omit owner/tenant/permission branches | Deep merge of `metadata` / `settings` from the client |
| Sensitive routes | Reject unknown keys (schema / OpenAPI) | Silent drop only |
| Privilege or money changes | Separate admin endpoint + audit | Optional fields on the public profile DTO |

## Server-owned field classes (start inventory)

| Class | Examples | Client on self-service routes |
| --- | --- | --- |
| Identity | `id`, `uuid` | never |
| Tenancy / ownership | `tenant_id`, `owner_id`, `user_id`, `org_id` | never (Homakov class) |
| Authorization | `role`, `is_admin`, `is_staff`, `permissions`, `scopes` | never |
| Money / ledger | `balance`, `balance_cents`, `credit`, `price` (when server-priced) | never |
| Trust flags | `verified`, `email_verified`, `kyc_status` | never |
| Secrets | `password_hash`, `token_digest`, `api_key_hash` | never (password via dedicated flow) |
| Timestamps | `created_at`, `updated_at`, `deleted_at` | never |

## Primary sources

- CWE-915: Improperly Controlled Modification of Dynamically-Determined Object Attributes — https://cwe.mitre.org/data/definitions/915.html
- OWASP Cheat Sheet Series: [Mass Assignment](https://cheatsheetseries.owasp.org/cheatsheets/Mass_Assignment_Cheat_Sheet.html)
- OWASP WSTG: Testing for Mass Assignment — https://owasp.org/www-project-web-security-testing-guide/latest/4-Web_Application_Security_Testing/07-Input_Validation_Testing/20-Testing_for_Mass_Assignment
- OWASP API Security Top 10 2023: [API3 Broken Object Property Level Authorization](https://owasp.org/API-Security/editions/2023/en/0xa3-broken-object-property-level-authorization/)
- GitHub Engineering: [Public Key Security Vulnerability and Mitigation](https://github.blog/news-insights/public-key-security-vulnerability-and-mitigation/) (2012-03-04; mass assignment on public key `user_id`)
- Egor Homakov: [Hacking rails/rails repo](http://homakov.blogspot.com/2012/03/how-to.html) (attack shape)
- Ruby on Rails Guides: [Securing Rails Applications](https://guides.rubyonrails.org/security.html) (strong parameters / permitted lists lineage)
- Spring Framework documentation: data binding allowed / disallowed fields (prefer dedicated input objects over `disallowedFields`)

## Sibling boundaries

| Concern | Skill |
| --- | --- |
| Which *row* / tenant object may be read or written | `enforce-object-level-authorization` |
| Which *properties* may be written from the request | **this skill** |
| `__proto__` / `constructor.prototype` key writes in JS | `prevent-prototype-pollution` |
| `unserialize` / `pickle` / gadget graphs | `prevent-insecure-deserialization` |
