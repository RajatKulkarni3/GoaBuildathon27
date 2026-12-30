# Judge Q&A — Honest Technical & Safety Answers

## 1. What does the ML model actually do vs. the rules?
- Scoring is deterministic: `0.6 × rule_score + 0.4 × (model_prob × 100) + claim_bonus` (capped at `100`).
- **Rules drive the verdict.** They catch modern scam combinations (`SMS + Network`, `Accessibility + Overlay`, `Notification Listener + SMS/Net`, `Install Packages + risky power`, hidden payloads, impersonation) and force `High risk` on critical combinations.
- **Model** (`HistGradientBoostingClassifier`, calibrated sigmoid on **2010–2012** Drebin-215) adds a supporting statistical pattern signal from **203** reproducible static features (`ml/feature_map.yaml`, exact count/order checked at runtime).
- **Per-app ML feature contributions are approximate:** they come from a Logistic Regression **linear surrogate model**, not exact SHAP values of the selected `hist_gradient_boosting` model.
- **LLM (optional, off by default)** can *only* reword explanations from fixed catalogue IDs — it never sees raw APK text and can never change the score or band.
- If `models/model_bundle.joblib` is missing or fails schema parity, Vigil shows **`"Limited check: model not loaded."`** and runs rules-only deterministically.

## 2. How old is the training dataset? Does this prove detection of 2026 WhatsApp banking scams?
- **No.** Drebin-215 (Yerima et al., Figshare `5854653`, API licence metadata returned `None`) contains malware collected in **2010–2012**.
- Test metrics on the 203-feature model (Precision `0.9507`, Recall `0.9563`, F1 `0.9535`, PR-AUC `0.9913`, FPR `0.0154`, threshold `0.41`, `TN=1085`, `FP=17`, `FN=15`, `TP=328` on **1,445** unseen deduplicated rows) reflect separation on that **2010–2012** benchmark **only**.
- Before splitting, we caught and removed **414 conflicting-label rows** and **7,397 exact duplicates** (`7,225` clean unique rows: `4,624` train / `1,156` val / `1,445` test, 0 overlap across splits).
- **Test-split probability distributions (`n=1,445`, 203-feature model):**
  - Benign (`n=1,102`): `min=0.0000`, `p10=0.0002`, `median=0.0022`, `mean=0.0284`, `p90=0.0678`, `max=0.9042`
  - Malware (`n=343`): `min=0.0344`, `p10=0.7467`, `median=0.9877`, `mean=0.9154`, `p90=0.9987`, `max=0.9997`
- **Live inert demo fixture (`TEST_APP_INERT_WEDDING_FIXTURE.apk`, 203-feature model):**
  - With `claimed_type='wedding_invite'`: `High risk (85.9)` = `60.0` rule (`100.0×0.6`) + `10.92` ML (`prob=0.2732 × 100 × 0.4`) + `15.0` claim bonus (also forced by `COMBO_ACCESSIBILITY_OVERLAY`).
  - Without claim: `High risk (70.9)` = `60.0` rule + `10.92` ML + `0.0` claim bonus.
  - *Honest caveat:* Rules drove the verdict on all inert manifest-only fixtures. Because these fixtures contain no real app code, **do not claim** from them that the ML model works or fails on real modern malware — modern-malware detection remains unmeasured.
- **Benign F-Droid evaluation (F-Droid open-source apps only — not banking apps; unchanged rules/thresholds):**
  - **Old 202-feature 30-app baseline:** **26 / 30** `No major indicators found`, **4 / 30** `High risk` (`org.kde.kdeconnect_tp`, `org.koreader.launcher.fdroid`, `org.localsend.localsend_app`, `dev.imranr.obtainium.fdroid`).
  - **New 203-feature 30-app rerun (after general `1f8b` gzip fix):** **27 / 29** `No major indicators found`, **2 / 29** `High risk` (`org.kde.kdeconnect_tp`, `org.koreader.launcher.fdroid`), `1` download timeout (`org.fossify.calendar`, not substituted). Both Flutter apps (`org.localsend.localsend_app` `16.4`, `dev.imranr.obtainium.fdroid` `16.2`) cleared. Median time `8.70s` (max `32.83s`).
  - **Fixed 15-app F-Droid holdout (203-feature model):** **10 / 12** `No major indicators found`, **1 / 12** `Needs review` (`org.fossify.phone`, `36.0`), **1 / 12** `High risk` (`org.fossify.messages`, `70.0`, `COMBO_SMS_NETWORK` — a legitimate SMS app), `3` HTTP 404s (`org.fossify.draw`, `com.wireguard.android`, `org.secuso.privacyfriendlyqrcodegenerator`, not substituted). Median time `6.10s` (max `12.04s`).
  - **Combined primary 203-feature runs: `3 High risk` and `1 Needs review` out of `41` completed benign scans (`29 + 12`), and why each was flagged:**
    1. `org.kde.kdeconnect_tp` (`High risk`, `70.0`, `rule=100.0`, `model=0.0255`): genuine remote-control tool combining Accessibility + Overlay + Notification Listener + SMS + Install Packages (`COMBO_ACCESSIBILITY_OVERLAY`, etc.).
    2. `org.koreader.launcher.fdroid` (`High risk`, `70.0`, `rule=83.0`, `model=0.0009`): bundles a genuine 19.8 MB 7-Zip archive `assets/module/koreader.7z` (`COMBO_HIDDEN_PAYLOAD_NET` / `DEEP_HIDDEN_PAYLOAD`, `hidden_guard=True`).
    3. `org.fossify.messages` (`High risk`, `70.0`, `rule=100.0`, `model=0.158`): genuine SMS messenger declaring SMS read/receive/send permissions triggering `COMBO_SMS_NETWORK`.
    4. `org.fossify.phone` (`Needs review`, `36.0`, `rule=60.0`, `model=0.0003`): genuine dialer app combining Overlay, call log, microphone, contacts, and shell API references (no critical combo).
  - **Separate retry of the 4 failed downloads (no substitutions):** `org.fossify.calendar` succeeded via `mirror.cyberbits.eu` (`No major indicators found`, `15.0`, `6.93s`, `model=0.001`). The other 3 (`org.fossify.draw`, `com.wireguard.android`, `org.secuso.privacyfriendlyqrcodegenerator`) returned `HTTP 404 Not Found` from `https://f-droid.org/api/v1/packages/<pkg>` (not published under those IDs in F-Droid's main repo).
  - See [BENIGN_EVAL.md](BENIGN_EVAL.md) for every row, failure, retry, and exact trigger.

## 3. Why don't you just add an allowlist for KDE Connect or Markor?
- **Allowlisting by app name or package name is unsafe** — scammers clone package names and names constantly.
- Instead, we fix only **general detector bugs** (like excluding compressed `.woff` web fonts and standard `1f8b` gzip text files from high-entropy payload triggers while keeping magic-byte disguised-DEX/APK checks running first).
- When a genuine remote-control tool like **KDE Connect** legitimately combines Accessibility + Notification Listener + SMS + Overlay + Install Packages, Vigil keeps the `High risk` capability warning (since if that exact app arrived in an unexpected WhatsApp message, you *must not* install it), **while** plainly explaining what those permissions could do and noting that some genuine remote-control tools need the same access.

## 4. What can static analysis NOT catch?
- Delayed payloads downloaded after installation, encrypted native code hidden inside legitimate-looking assets, server-side C2 changes, and runtime evasion.
- Because static analysis cannot prove safety, Vigil **never calls any app `"safe"`** — the lowest band is **`No major indicators found`** (styled in calm blue) and every result advises using the official app store.

## 5. How do you handle split APKs (`.apks`, `.xapk`, `.aab`)?
- Not supported yet. They fail cleanly with **`"Not supported, not checked"`** rather than returning a misleading partial verdict.

## 6. How do you protect privacy and prevent localhost attacks?
- Uploaded APKs are deleted in a `finally` block right after scanning (success, failure, timeout, or startup cleanup).
- Pasted message text stays strictly local in memory for keyword hint matching — never stored, logged, exported, or sent to any LLM.
- The local server blocks DNS-rebinding `Host` headers and cross-origin state-changing requests (`Origin`).
- The PNG warning card generated by `"Send to someone I trust"` contains only verdict, up to 3 reasons, next step, official-store reminder, and `1930` / `cybercrime.gov.in` — no pasted message text, APK URLs, or file paths.
- Release Android builds block cleartext LAN HTTP (`network_security_config.xml` localhost-only); debug builds allow RFC1918 LAN HTTP for opt-in Wi-Fi QR pairing while still blocking plain HTTP to public hosts.
