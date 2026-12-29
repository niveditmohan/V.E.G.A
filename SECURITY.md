# Security policy

## Reporting a vulnerability

Please **do not open a public issue** for a security problem. Use GitHub's private vulnerability reporting (the "Report a vulnerability" button on the repository's Security tab). Include what you found, steps to reproduce, and the version. Do not include other people's personal data or real API keys.

This is a volunteer project, so replies are best-effort, but reports are taken seriously and credited if you wish.

## Design notes and limits

- The launcher listens on `127.0.0.1` only and rejects requests with a foreign `Origin`, a wrong `Host` or `Sec-Fetch-Site: cross-site`. Do not expose it to a network, tunnel or reverse proxy.
- File operations are limited to `data/projects/<id>/`. The fetch helper refuses private, loopback and link-local addresses and redirects to them.
- The launcher does not log URLs, queries or request bodies.
- API keys live in browser storage only.
- **The CAD runner filters generated Python on a best-effort basis. It is not a sandbox.** Code produced by an AI model runs with your user's permissions. Only run Vega on prompts and models you trust, and consider running it inside a container or VM.
- Third-party scripts (Leaflet, hls.js) load from a CDN without subresource-integrity hashes. Vendor them locally if that matters for your threat model.
