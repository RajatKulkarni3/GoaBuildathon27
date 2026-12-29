# Three-Minute Demo Script — Vigil (APK Risk Analyser)

## Setup Before Presenting
1. Start the server: `./start.sh` (or `docker compose up --build`), open `http://127.0.0.1:8000`.
2. Optional phone: connect Android via USB and run `./scripts/connect-usb.sh`.
3. Have one harmless benign F-Droid APK ready on the laptop/phone (never malware!).

## Minute 1 — The Problem & Calm UX
- Explain: middle-aged users receive wedding-invite / electricity-bill / KYC `.apk` files on WhatsApp and need to know what to do in under 10 seconds.
- Show the **Check** screen: one large button, calm wording, no jargon, `Connected` indicator.
- Click the **Wedding invitation (High risk example)** `Sample` card. Point out the clear `Sample` badge, icon + colour + text verdict (`Do not install this app`), top 3 plain reasons, and **Promise vs. Proof** contradiction list.

## Minute 2 — Real Safety & Help Actions
- Click **`I already installed it`** → show India helpline **1930** and `cybercrime.gov.in` with ordered calm checklist.
- Upload a **benign F-Droid APK** (or share from phone via USB) → show live plain-word progress and real static result, pointing out the mandatory reminder to still use the official app store (never calls an app "safe").
- Mention uploaded APK bytes are deleted immediately in a `finally` block.

## Minute 3 — Expert View & ML Honesty
- Toggle **Expert view** ON in the top bar.
- Open **Show details** on the report → show numeric score breakdown, ECharts charts with table fallbacks, evidence citations, deep static checks, and JSON / XSS-safe HTML exports.
- Open **Model** → show real Drebin-215 metrics (deduplicated from 15,036 to 7,219 rows; 202/215 mapped features; HGB F1 `0.9455`, PR-AUC `0.9880`, FPR `0.0145`), interactive threshold slider, ablations, evasion drop, and the **honest 2010–2012 dataset age warning**.

## Known Limitations
- Drebin-215 malware samples are from 2010–2012 (does not measure modern banking trojans).
- F-Droid 50+ benign APK false-alarm benchmark not run yet.
- Physical Android phone testing and 3-person non-technical user test pending manual execution.
- Optional dynamic sandbox lab (P3) is scaffolded and disabled by default pending emulator setup.
