# Deployment Guide — Vigil (APK Risk Analyser)

> Current prototype runs locally on the user's computer (`127.0.0.1:8000`). Do **not** deploy publicly without adding the controls below.

## What Public Hosting Would Require
1. **HTTPS / TLS termination:** reverse proxy (e.g., Caddy/Nginx) with valid TLS certificates; never transmit uploads or pairing tokens over plain HTTP on public networks.
2. **Rate limiting & abuse protection:** per-IP upload quotas, concurrent subprocess worker caps, disk temp-space monitoring, and CAPTCHA/bot protection for anonymous uploads.
3. **Strict container isolation:** non-root worker pods with read-only root filesystem, CPU/RAM cgroups, seccomp/AppArmor, and ephemeral tmpfs for uploads so Androguard subprocesses cannot exhaust host memory or access other tenants.
4. **User data privacy:** clear retention policy for report history (or stateless ephemeral reports without SQLite persistence), zero storage of uploaded APKs or pasted messages, and transparent privacy notice.
5. **Authentication & multi-tenancy:** optional signed report tokens or user accounts so users cannot read each other's scan IDs.
6. **Estimated cost:** small CPU instance + TLS proxy; keep out of scope under current zero-spending prototype policy.
