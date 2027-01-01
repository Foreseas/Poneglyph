---
name: support-universal-links-and-app-links
description: "Use this when links should open the mobile app (iOS Universal Links, Android App Links) and fall back to the website. Covers apple-app-site-association and assetlinks.json hosting rules, verification, path patterns, handling links in app routing, deferred deep links, and testing."
metadata:
  version: "1.0.1"
  tags: "deep-links, universal-links, app-links, apple-app-site-association, assetlinks, mobile, routing"
  example-task: "Links in our emails open the browser instead of the app on iOS and show a chooser on Android. Set up verified links."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Support universal links and app links

## Decision table

| Situation | Do |
| --- | --- |
| iOS | /.well-known/apple-app-site-association served as JSON over HTTPS without redirects, applinks entitlement in the app |
| Android | /.well-known/assetlinks.json with SHA-256 signing cert fingerprints, intent-filter autoVerify=true |
| Paths | only claim paths the app handles; exclude web-only paths |
| App not installed | link opens the website, which offers install; deferred deep link via your own attribution |

## Commands and code

`apple-app-site-association`:

```json
{"applinks": {"details": [{"appIDs": ["TEAMID.com.acme.app"],
  "components": [{"/": "/orders/*"}, {"/": "/admin/*", "exclude": true}]}]}}
```

`assetlinks.json`:

```json
[{"relation": ["delegate_permission/common.handle_all_urls"],
  "target": {"namespace": "android_app", "package_name": "com.acme.app", "sha256_cert_fingerprints": ["AB:CD:..."]}}]
```

## Pitfalls

- Play App Signing re-signs the app; use the Play Console signing certificate fingerprint, not only the upload key.
- Email click tracking redirects through another domain, which breaks universal links; whitelist or disable tracking for those links.
- iOS caches the association file via Apple's CDN; changes can take time to propagate.
- Validate all deep link parameters; links are untrusted input that can trigger in-app actions.
