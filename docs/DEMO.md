# Three-Minute Offline Demo Script — Vigil (APK Risk Analyser)

Works **100% offline** with zero API key (`GEMINI_API_KEY` blank).

## Setup Before Presenting
1. Run `./start.sh` (or `docker compose up --build`), open `http://127.0.0.1:8000`.
2. Keep one **benign F-Droid APK** (e.g., Markor or F-Droid client) ready locally — never malware.
3. Fallback: if live upload stalls, switch cleanly to the labelled `Sample` reports.

## Minute 1 — Wedding-Invite Contradiction & Calm Result (`0:00–1:00`)
- Frame the problem: a middle-aged relative gets `Wedding_Invitation_2026.apk` on WhatsApp. They need the right action in **under 10 seconds** without installing it.
- On **Check**, point out one calm action, no jargon, and the `Connected` badge.
- Click **Wedding invitation (High risk example)** (visibly labelled **`Sample`** — synthetic data).
- Show:
  - Verdict: **Do not install this app** (icon + colour + text).
  - **Promise vs. Proof mismatch**: *"It claims to be a wedding or event invitation, but it can watch and tap your screen for you / read your bank OTPs."*
  - Top 3 plain reasons, ordered next steps, and mandatory official-store reminder.

## Minute 2 — Instant Language Switch & Shareable PNG Warning Card (`1:00–2:00`)
- Click **`हिंदी`** then **`मराठी`** in the top bar: instant offline translation of the primary path (note banner explicitly flags translations need native-speaker review).
- Switch back to **`EN`** and click **`Send to someone I trust`**: generates a **local PNG warning card** (verdict, up to 3 reasons, next step, official-store reminder, **`1930` & `cybercrime.gov.in`**) — zero pasted message text, URLs, or file paths. Falls back to text copy if image sharing isn't supported.
- Click **`I already installed it`** to show the India `1930` / `cybercrime.gov.in` emergency checklist.

## Minute 3 — Live Inert Test Fixture, Benign Scan & Honest Limitations (`2:00–3:00`)
- Optional live High risk scan: run `uv run python scripts/build_demo_fixture.py` beforehand to build `data/demo_fixture/TEST_APP_INERT_WEDDING_FIXTURE.apk` (**manifest-only test app, zero executable code, gitignored**).
- Upload one harmless **benign F-Droid APK** (live static scan — APK bytes are deleted in `finally` right after checking).
- Show **`No major indicators found`** in **calm blue** (never `"safe"`, never green) with the official app store reminder.
- Mention **split app bundles (`.apks`, `.xapk`, `.aab`)** cleanly return *"Not supported, not checked"* on both client and server.
- Toggle **Expert view** ON → open **Model** to state **honest limitations**:
  - Drebin-215 training malware is from **2010–2012** (modern-malware detection is unmeasured).
  - Unchanged F-Droid-only baseline: **4 / 30** benign F-Droid apps triggered `High risk` (26 / 30 `No major indicators found`).
  - Rules decided all six inert fixture checks (do not claim ML performance on modern malware from inert fixtures).
  - Static analysis cannot catch delayed or encrypted runtime behaviour.
