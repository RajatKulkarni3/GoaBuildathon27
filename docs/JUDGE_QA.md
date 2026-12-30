# Judge Q&A — Honest Technical & Safety Answers

## 1. What does the ML model actually do vs. the rules?
- Scoring is deterministic: `0.6 × rule_score + 0.4 × (model_prob × 100) + claim_bonus` (capped at `100`).
- **Rules** catch modern scam combinations (`SMS + Network`, `Accessibility + Overlay`, `Notification Listener + SMS/Net`, `Install Packages + risky power`, hidden payloads, impersonation). They enforce `High risk` on critical combinations.
- **Model** (`HistGradientBoostingClassifier`, calibrated sigmoid on Drebin-215) adds a statistical pattern signal from 202 reproducible static features.
- **LLM (optional, off by default)** can *only* reword explanations from fixed catalogue IDs — it never sees raw APK text and can never change the score or band.
- If `models/model_bundle.joblib` is missing, Vigil shows **`"Limited check: model not loaded."`** and runs rules-only deterministically.

## 2. How old is the training dataset? Does this prove detection of 2026 WhatsApp banking scams?
- **No.** Drebin-215 (Yerima et al., Figshare `5854653`, API licence metadata returned `None`) contains malware collected in **2010–2012**.
- High test metrics (Precision `0.9525`, Recall `0.9386`, F1 `0.9455`, PR-AUC `0.9880`, FPR `0.0145` on 1,444 unseen deduplicated apps) reflect separation on that 2010–2012 benchmark **only**.
- Before splitting, we caught and removed **417 conflicting-label rows** and **7,400 exact duplicates** (0 overlap across train/val/test).
- **Test-split probability distributions** (`n=1,444`):
  - Benign (`n=1,102`): `min=0.0000`, `p10=0.0000`, `median=0.0007`, `mean=0.0245`, `p90=0.0420`, `max=0.9785`
  - Malware (`n=342`): `min=0.0084`, `p10=0.6855`, `median=0.9922`, `mean=0.9098`, `p90=0.9995`, `max=0.9999`
- **Inert manifest-only fixture APKs (rules decided all six fixtures):**
  - `smsnet` (`READ_SMS` + `INTERNET`): `rule=67.0`, `model_prob=0.2068` → `High risk (70.0)`
  - `accoverlay` (`Accessibility` + `Overlay`): `rule=96.0`, `model_prob=0.0474` → `High risk (70.0)`
  - `accsms` (`Accessibility` + `READ_SMS`): `rule=96.0`, `model_prob=0.0928` → `High risk (70.0)`
  - `notifsms` (`NotificationListener` + `INTERNET`): `rule=69.0`, `model_prob=0.1373` → `High risk (70.0)`
  - `installrisky` (`REQUEST_INSTALL_PACKAGES` + `READ_SMS`): `rule=85.0`, `model_prob=0.0928` → `High risk (70.0)`
  - `hiddennet` (`INTERNET` + disguised DEX in `assets/`): `rule=71.0`, `model_prob=0.1373` → `High risk (70.0)`
  - *Honest caveat:* Rules forced `High risk` on all 6 inert fixtures. Because these fixtures are minimal manifest-only test APKs with zero real app code, **do not claim** from these numbers that the ML model works or fails on real modern malware — modern-malware detection remains unmeasured.
- **Benign F-Droid baseline (unchanged detector, F-Droid only — not banking apps):**
  - **4 / 30** official F-Droid apps triggered `High risk` (`org.kde.kdeconnect_tp`, `org.koreader.launcher.fdroid`, `org.localsend.localsend_app`, `dev.imranr.obtainium.fdroid`). **26 / 30** returned `No major indicators found`.
  - See [BENIGN_EVAL.md](BENIGN_EVAL.md) for every single row.

## 3. Why don't you just add an allowlist for KDE Connect or Markor?
- **Allowlisting by app name or package name is unsafe** — scammers clone package names and names constantly.
- Instead, we fix only **general detector bugs** (like excluding compressed `.woff` web fonts from high-entropy payload triggers while keeping magic-byte disguised-DEX checks running first).
- When a genuine remote-control tool like **KDE Connect** legitimately combines Accessibility + Notification Listener + SMS + Overlay + Install Packages, Vigil keeps the `High risk` capability warning (since if that exact app arrived in an unexpected WhatsApp message, you *must not* install it), **while** plainly explaining what those permissions could do and noting that some genuine remote-control tools need the same access.

## 4. What can static analysis NOT catch?
- Delayed payloads downloaded after installation, encrypted native code hidden inside legitimate-looking assets, server-side C2 changes, and emulator-aware evasion.
- Because static analysis cannot prove safety, Vigil **never calls any app `"safe"`** — the lowest band is **`No major indicators found`** (styled in calm blue) and every result advises using the official app store.

## 5. How do you handle split APKs (`.apks`, `.xapk`, `.aab`)?
- Not supported yet. They fail cleanly with **`"Not supported, not checked"`** rather than returning a misleading partial verdict.

## 6. How do you protect privacy and prevent localhost attacks?
- Uploaded APKs are deleted in a `finally` block right after scanning (success, failure, timeout, or startup cleanup).
- Pasted message text stays strictly local in memory for keyword hint matching — never stored, logged, exported, or sent to any LLM.
- The local server blocks DNS-rebinding `Host` headers and cross-origin state-changing requests (`Origin`).
- The PNG warning card generated by `"Send to someone I trust"` contains only verdict, up to 3 reasons, next step, official-store reminder, and `1930` / `cybercrime.gov.in` — no pasted message text, APK URLs, or file paths.
- Android Wi-Fi cleartext LAN traffic is **intentionally blocked** (`network_security_config.xml` localhost-only); Android Wi-Fi mode is marked unsupported.
