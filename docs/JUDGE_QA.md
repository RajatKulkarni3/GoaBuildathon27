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
- **Benign F-Droid baseline (unchanged 202-feature baseline, F-Droid only — not banking apps):**
  - **4 / 30** official F-Droid apps triggered `High risk` (`org.kde.kdeconnect_tp`, `org.koreader.launcher.fdroid`, `org.localsend.localsend_app`, `dev.imranr.obtainium.fdroid`). **26 / 30** returned `No major indicators found`.
  - See [BENIGN_EVAL.md](BENIGN_EVAL.md) for every row. Re-evaluation on the 203-feature model + 15-app holdout is pending.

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
