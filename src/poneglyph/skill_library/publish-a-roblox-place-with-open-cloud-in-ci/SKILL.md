---
name: publish-a-roblox-place-with-open-cloud-in-ci
description: "use this when publishing a Roblox place file (.rbxl/.rbxlx) automatically from CI or a script with Open Cloud, building a release pipeline for a Rojo project, or when an automated publish uploads a new version but the live game does not change (Open Cloud veröffentlichen, Place publizieren, CI/CD Roblox, API Key, automatisches Deployment)."
metadata:
  version: "1.0.1"
  status: "partial"
  basis: "Roblox creator docs (repo Roblox/creator-docs 83b1fed, 2026-12-24): Usage guide for place publishing was opened; endpoint, method, headers, form fields, published flag, permissions, group key restriction, operation polling and instance-type limits below were compared with that page 2026-12-29: operation flow and response fields in usage-place-publishing and key handling in cloud/auth/api-keys (creator-docs c8bbcdb)."
  not-checked: "no request was sent and no place was published; the script was only run offline against a stubbed curl"
  resources: "references/background.md"
  tags: "roblox, open-cloud, publishing, ci, deployment, api-key"
  example-task: "Publish a built Roblox place to a staging place on every merge to main, using an API key stored as a CI secret."
---
# Publish a Roblox place with Open Cloud in CI

## When to use / not
- Automated publishing of existing places from CI or tooling.
- Not for creating new experiences, uploading other asset types, or manual publishing from Studio.

## Steps
1. Create an API key on the Creator Dashboard under your user account, not a group: group-owned API keys cannot be granted the publish permission.
2. Give the key Access Permissions: universe for the game with the publish operation (universe:publish). To save versions without publishing, add universe-places with write (universe-places:write).
3. Treat the key like a password: store it as a protected, masked CI secret, pass it through an environment variable, and keep it out of commits, logs and command-line arguments.
4. Find the Place ID (Places tab of the game; it is in the URL) and check that it is numeric before use. For the Assets API the Place ID is also the asset ID.
5. Build the place file (e.g. rojo build -o build.rbxl).
6. Send PATCH https://apis.roblox.com/assets/v1/assets/{placeId} with header x-api-key, form field request={"assetId": placeId, "assetType": "Place", "published": true} and form field fileContent with the file (application/octet-stream for .rbxl, application/xml for .rbxlx). Without published: true the upload is saved only as a new unpublished version.
7. The response contains an operation path `operations/{operationId}`. Validate that path, record it, then poll `GET https://apis.roblox.com/assets/v1/operations/{operationId}` until `done` is true. Check HTTP errors and set connect and total timeouts on every request. If polling times out, resume polling the same operation instead of uploading again.
8. Parse the JSON properly and report success only if `done` is true, there is no `error`, `response.path` is `assets/{placeId}`, `revisionId` is present and `isPublished` is true.
9. Know the limit: the API does not update certain instance types (EditableImage, EditableMesh, PartOperation, SurfaceAppearance, BaseWrap); publish from Studio after changing them.

## Example
The publish script and offline negative tests are in the background.

## Pitfalls
- Forgetting published: true: a new version is stored but the live place stays unchanged.
- Creating the key under a group: publish permission cannot be granted.
- Treating the upload response as success without polling the operation.
- Putting the API key in the repository or logs.
- Expecting changes to EditableMesh/PartOperation etc. to be published by the API.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
