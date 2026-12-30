# Threat Model — Vigil (APK Risk Analyser)

## 1. Upload & Parser Attacks
| Threat | Mitigation |
| --- | --- |
| ZIP bombs / decompression DoS | Enforced streaming upload cap (`MAX_UPLOAD_MB=100`), total uncompressed cap (`500 MB`), max entry count (`15,000`), and compression ratio check before extraction. |
| Path traversal inside ZIP | `validator.py` rejects `..`, absolute paths, drive letters, backslashes, and null bytes; never extracts archive entries to user-controlled paths. |
| Malformed / hostile APKs crashing server | Androguard runs in an isolated child subprocess with hard timeout (`ANALYSER_TIMEOUT_SECONDS=60`) and graceful partial-result fallback. |
| Leftover APK bytes on disk | Random temp filenames (`tmp-<hex>.upload`), always deleted in `finally` on success or failure. |

## 2. Untrusted APK Text & Prompt Injection
- **HTML/XSS:** `exports.py` applies strict `html.escape(..., quote=True)` to every dynamic field in print-ready HTML exports. React escapes all rendered JSX text.
- **LLM prompt injection & data leakage:** raw APK strings, package names, app names, URLs, domains, and pasted messages are **never** sent to any LLM. `explainer.py` sends only fixed allowlisted fields from `rules/catalogue.yaml` (`id`, `category`, `severity`, `title`, `plain_reason`). LLM output cannot alter the deterministic score or band, and replies claiming an app is "safe" trigger immediate template fallback.
- **Never fetches APK URLs:** extracted domains/URLs are stored as text evidence only.

## 3. Network Exposure & Wi-Fi Mode
- **Default (USB mode):** server binds to `127.0.0.1:8000` only; phone uses `adb reverse tcp:8000 tcp:8000`. Container runs non-root.
- **Opt-in Wi-Fi mode (`WIFI_MODE=true`):** every `/api/*` endpoint except pairing requires a revocable bearer token exchanged from a short-lived (`180s`), single-use pairing code created only on localhost. **Android Wi-Fi mode is explicitly unsupported** because `network_security_config.xml` intentionally restricts cleartext HTTP to `localhost` and `127.0.0.1` only; cleartext LAN traffic is never enabled.
- **Known residual risk:** without HTTPS/TLS, HTTP traffic and bearer tokens on local Wi-Fi could be sniffed by others on the same network. UI and API responses explicitly warn **trusted networks only**.

## 4. Dynamic Sandbox Lab (P3 — Disabled by Default)
- **Sandbox escape risk:** hostile APKs could attempt kernel/emulator exploits. Mitigation: emulator runs outside the app container, restored to clean snapshot per run, zero real accounts/SIM/contacts.
- **Network exfiltration risk:** real internet and LAN traffic must be blocked and redirected to a local fake server before any run. `check_sandbox_isolation()` fails closed if any check is false.
- **Evasion / false negatives:** apps can detect emulators, pin certificates, encrypt traffic, or delay forwarding. Therefore `nothing_observed` never lowers the score and is strictly separate from `did_not_run`.
- **MobSF vs. custom harness:** custom lightweight harness (`sandbox.py`) chosen for explicit fail-closed isolation checks and bait-OTP matching without heavy third-party container stacks; MobSF can be evaluated later if full dynamic instrumentation is approved.
