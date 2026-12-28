# Security Policy

## Supported Versions

| Version | Supported |
| ------- | --------- |
| 0.1.x   | Current development branch |

## Reporting a Vulnerability

If you discover a security vulnerability in BharatContract AI, please do **not** open a public issue. Use GitHub's private security advisory reporting on this repository to share reproduction details and impact.

## Current Security Posture & Known Trade-Offs

- **Authentication is off by default** (`AUTH_ENABLED=false`) so the local demo works with zero setup. Do **not** expose an unauthenticated instance on a public network.
- **Production secret guard:** With `AUTH_ENABLED=true`, `app/main.py` refuses to start in `production`, `prod`, or `staging` if `AUTH_SECRET_KEY` is still the shipped development default (`dev-insecure-secret-change-me`).
- **Row-level isolation:** When authentication is enabled, contracts, jobs, and graph queries are scoped to the uploading `owner` and return `HTTP 404` (rather than `403`) for other users' IDs.
- **Login throttling:** `POST /api/v1/auth/token` locks a username for `60` seconds after `5` consecutive failed attempts (`HTTP 429`). State is stored in process memory and does not persist across restarts or share across replicas.
- **Frontend token storage:** The Next.js UI stores bearer tokens in `localStorage` (`AUTH_STORAGE_KEY`), which is readable by page JavaScript (XSS exposure). Moving to `HttpOnly` cookies with CSRF protection would be required for hardened production deployments.
- **No external secrets in frontend code:** Database URLs and signing keys belong strictly in backend `.env` configuration.
