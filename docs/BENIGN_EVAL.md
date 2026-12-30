# Benign Evaluation — 30 Official F-Droid APKs (Unchanged Baseline)

> Sample is **F-Droid open-source apps only** (does not represent banking apps). Each APK was downloaded one at a time, scanned with the full static pipeline on branch  (before any further detector changes), and **deleted immediately after its run**.

## Summary
- **Apps evaluated:** 30
- **Band distribution:** {'No major indicators found': 26, 'High risk': 4}
- **High risk false alarms:** 4 / 30
- **Median scan time:** 7.84s · **Worst scan time:** 31.85s · **Min:** 1.42s

## Per-App Results
| # | Package | Size (MB) | Band | Total | Rule | Model Prob | Non-zero Feats | Time (s) | Partial | Hidden Guard | Triggered Rules |
| ---: | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| 1 | `org.fdroid.fdroid` | 12.18 | No major indicators found | 19.8 | 33.0 | 0.0001 | 26 | 15.95 | False | False | PERM_INSTALL_PACKAGES, PERM_CAMERA, PERM_RECEIVE_BOOT, PERM_INTERNET |
| 2 | `net.gsantner.markor` | 11.3 | No major indicators found | 13.2 | 22.0 | 0.0003 | 22 | 9.31 | False | False | PERM_INSTALL_PACKAGES, PERM_INTERNET |
| 3 | `com.aurora.store` | 8.93 | No major indicators found | 34.2 | 57.0 | 0.0001 | 25 | 12.62 | False | False | PERM_INSTALL_PACKAGES, PERM_DEVICE_ADMIN, API_SHELL_EXEC, PERM_RECEIVE_BOOT, PERM_INTERNET |
| 4 | `org.schabi.newpipe` | 16.19 | No major indicators found | 23.4 | 39.0 | 0.0001 | 27 | 11.48 | False | False | PERM_OVERLAY, API_SHELL_EXEC, PERM_RECEIVE_BOOT, PERM_INTERNET |
| 5 | `com.fsck.k9` | 10.67 | No major indicators found | 12.6 | 21.0 | 0.0001 | 24 | 11.17 | False | False | PERM_READ_CONTACTS, PERM_CAMERA, PERM_RECEIVE_BOOT, PERM_INTERNET |
| 6 | `org.briarproject.briar.android` | 48.34 | No major indicators found | 7.8 | 13.0 | 0.0003 | 26 | 9.09 | False | False | PERM_CAMERA, PERM_RECEIVE_BOOT, PERM_INTERNET |
| 7 | `org.kde.kdeconnect_tp` | 7.02 | High risk | 70.0 | 100.0 | 0.0027 | 44 | 7.87 | False | False | COMBO_ACCESSIBILITY_OVERLAY, COMBO_ACCESSIBILITY_SMS, COMBO_SMS_NETWORK, COMBO_NOTIF_SMS_NET, COMBO_INSTALL_RISKY, PERM_ACCESSIBILITY, PERM_NOTIFICATION_LISTENER, PERM_READ_SMS… |
| 8 | `org.videolan.vlc` | 49.08 | No major indicators found | 22.2 | 37.0 | 0.0 | 35 | 31.85 | False | False | PERM_OVERLAY, PERM_RECORD_AUDIO, PERM_RECEIVE_BOOT, PERM_INTERNET |
| 9 | `com.beemdevelopment.aegis` | 6.55 | No major indicators found | 13.8 | 23.0 | 0.0007 | 22 | 4.59 | False | False | API_SHELL_EXEC, PERM_CAMERA, PERM_RECEIVE_BOOT |
| 10 | `org.koreader.launcher.fdroid` | 29.29 | High risk | 70.0 | 83.0 | 0.0001 | 23 | 1.42 | False | True | COMBO_HIDDEN_PAYLOAD_NET, DEEP_HIDDEN_PAYLOAD, API_SHELL_EXEC, PERM_INTERNET |
| 11 | `de.danoeh.antennapod` | 15.82 | No major indicators found | 4.2 | 7.0 | 0.0002 | 34 | 7.04 | False | False | PERM_RECEIVE_BOOT, PERM_INTERNET |
| 12 | `org.tasks` | 25.03 | No major indicators found | 15.0 | 25.0 | 0.0003 | 25 | 12.35 | False | False | API_SHELL_EXEC, PERM_LOCATION, PERM_RECEIVE_BOOT, PERM_INTERNET |
| 13 | `org.transdroid.lite` | 3.5 | No major indicators found | 4.2 | 7.0 | 0.0001 | 30 | 2.69 | False | False | PERM_RECEIVE_BOOT, PERM_INTERNET |
| 14 | `com.kunzisoft.keepass.libre` | 15.61 | No major indicators found | 7.2 | 12.0 | 0.0006 | 18 | 17.47 | False | False | API_SHELL_EXEC |
| 15 | `org.secuso.privacyfriendlydicer` | 2.77 | No major indicators found | 10.2 | 17.0 | 0.0001 | 23 | 2.35 | False | False | API_DYNAMIC_CODE, PERM_RECEIVE_BOOT |
| 16 | `org.secuso.privacyfriendlynotes` | 8.09 | No major indicators found | 12.6 | 21.0 | 0.0007 | 29 | 9.08 | False | False | PERM_RECORD_AUDIO, PERM_CAMERA, PERM_RECEIVE_BOOT |
| 17 | `de.ccc.events.badge.card10` | 3.7 | No major indicators found | 7.8 | 13.0 | 0.0001 | 34 | 5.72 | False | False | PERM_LOCATION, PERM_RECEIVE_BOOT, PERM_INTERNET |
| 18 | `org.breezyweather` | 19.93 | No major indicators found | 7.8 | 13.0 | 0.0007 | 24 | 8.6 | False | False | PERM_LOCATION, PERM_RECEIVE_BOOT, PERM_INTERNET |
| 19 | `org.localsend.localsend_app` | 44.72 | High risk | 70.0 | 96.0 | 0.0007 | 22 | 3.25 | False | True | COMBO_HIDDEN_PAYLOAD_NET, DEEP_HIDDEN_PAYLOAD, PERM_INSTALL_PACKAGES, PERM_RECEIVE_BOOT, PERM_INTERNET |
| 20 | `com.looker.droidify` | 5.72 | No major indicators found | 27.2 | 45.0 | 0.0039 | 20 | 6.39 | False | False | PERM_INSTALL_PACKAGES, API_SHELL_EXEC, PERM_CAMERA, PERM_RECEIVE_BOOT, PERM_INTERNET |
| 21 | `com.github.libretube` | 8.82 | No major indicators found | 4.4 | 7.0 | 0.0047 | 19 | 7.81 | False | False | PERM_RECEIVE_BOOT, PERM_INTERNET |
| 22 | `org.openhab.habdroid` | 7.92 | No major indicators found | 17.4 | 29.0 | 0.0001 | 37 | 8.02 | False | False | PERM_RECORD_AUDIO, PERM_LOCATION, PERM_CAMERA, PERM_RECEIVE_BOOT, PERM_INTERNET |
| 23 | `com.amaze.filemanager` | 12.15 | No major indicators found | 27.6 | 46.0 | 0.0 | 31 | 7.29 | False | False | PERM_INSTALL_PACKAGES, API_DYNAMIC_CODE, API_SHELL_EXEC, PERM_INTERNET |
| 24 | `dev.imranr.obtainium.fdroid` | 33.01 | High risk | 70.0 | 96.0 | 0.0003 | 33 | 2.52 | False | True | COMBO_HIDDEN_PAYLOAD_NET, DEEP_HIDDEN_PAYLOAD, PERM_INSTALL_PACKAGES, PERM_RECEIVE_BOOT, PERM_INTERNET |
| 25 | `org.fossify.gallery` | 36.76 | No major indicators found | 10.2 | 17.0 | 0.0002 | 23 | 8.4 | False | False | API_SHELL_EXEC, PERM_RECEIVE_BOOT |
| 26 | `org.fossify.math` | 6.72 | No major indicators found | 8.0 | 12.0 | 0.0197 | 9 | 5.23 | False | False | API_SHELL_EXEC |
| 27 | `org.fossify.notes` | 9.09 | No major indicators found | 10.3 | 17.0 | 0.0024 | 16 | 5.82 | False | False | API_SHELL_EXEC, PERM_RECEIVE_BOOT |
| 28 | `org.fossify.calendar` | 7.85 | No major indicators found | 15.0 | 25.0 | 0.0001 | 21 | 6.46 | False | False | API_SHELL_EXEC, PERM_READ_CONTACTS, PERM_RECEIVE_BOOT |
| 29 | `org.fossify.contacts` | 8.2 | No major indicators found | 15.1 | 25.0 | 0.0021 | 16 | 8.1 | False | False | API_SHELL_EXEC, PERM_READ_CONTACTS, PERM_RECEIVE_BOOT |
| 30 | `org.fossify.filemanager` | 9.57 | No major indicators found | 19.2 | 32.0 | 0.0001 | 19 | 7.23 | False | False | PERM_INSTALL_PACKAGES, API_SHELL_EXEC |

## Explanations for All Non-Lowest-Band Results (4 / 30)
- **`org.kde.kdeconnect_tp`** (High risk, total=70.0, rule=100.0, model=0.0027): triggered `['COMBO_ACCESSIBILITY_OVERLAY', 'COMBO_ACCESSIBILITY_SMS', 'COMBO_SMS_NETWORK', 'COMBO_NOTIF_SMS_NET', 'COMBO_INSTALL_RISKY', 'PERM_ACCESSIBILITY', 'PERM_NOTIFICATION_LISTENER', 'PERM_READ_SMS', 'PERM_OVERLAY', 'PERM_INSTALL_PACKAGES', 'PERM_RECEIVE_SMS', 'PERM_SEND_SMS', 'PERM_CALL_LOG', 'PERM_RECORD_AUDIO', 'PERM_READ_CONTACTS', 'PERM_LOCATION', 'PERM_CAMERA', 'PERM_RECEIVE_BOOT', 'PERM_INTERNET']` · hidden evidence: `['reflection:Ljava/lang/Class;->forName']`
- **`org.koreader.launcher.fdroid`** (High risk, total=70.0, rule=83.0, model=0.0001): triggered `['COMBO_HIDDEN_PAYLOAD_NET', 'DEEP_HIDDEN_PAYLOAD', 'API_SHELL_EXEC', 'PERM_INTERNET']` · hidden evidence: `['high_entropy_asset:assets/module/koreader.7z', 'dynamic_load:Ljava/lang/System;->loadLibrary', 'reflection:Ljava/lang/Class;->forName']`
- **`org.localsend.localsend_app`** (High risk, total=70.0, rule=96.0, model=0.0007): triggered `['COMBO_HIDDEN_PAYLOAD_NET', 'DEEP_HIDDEN_PAYLOAD', 'PERM_INSTALL_PACKAGES', 'PERM_RECEIVE_BOOT', 'PERM_INTERNET']` · hidden evidence: `['high_entropy_asset:assets/flutter_assets/NOTICES.Z', 'reflection:Ljava/lang/Class;->forName']`
- **`dev.imranr.obtainium.fdroid`** (High risk, total=70.0, rule=96.0, model=0.0003): triggered `['COMBO_HIDDEN_PAYLOAD_NET', 'DEEP_HIDDEN_PAYLOAD', 'PERM_INSTALL_PACKAGES', 'PERM_RECEIVE_BOOT', 'PERM_INTERNET']` · hidden evidence: `['high_entropy_asset:assets/flutter_assets/NOTICES.Z', 'dynamic_load:Ldalvik/system/PathClassLoader;-><init>', 'reflection:Ljava/lang/Class;->forName']`

---

# 203-Feature Model Reruns (After General `1f8b` Gzip Fix — Unchanged Rules & Thresholds)

> Evaluated with `models/model_bundle.joblib` (**203 features**, SHA-256 `5406cbcb153c098e2f2ad07aeadab7221afc05ae496266280c4ac016b9979fa0`). `model_available=True` for **all** completed scans. **No rules, thresholds, or model weights were changed.** No failed apps were substituted. Each downloaded APK was deleted immediately after its run (`data/benign_apks/` empty afterwards).

## A. 30-App Baseline Rerun (29 / 30 Completed, 1 Failed)
- **Band distribution:** {'No major indicators found': 27, 'High risk': 2}
- **Change vs. old 202-feature baseline (`26/30` low, `4/30` High risk):**
  - `org.localsend.localsend_app`: **`High risk (70.0)` → `No major indicators found (16.4)`** (`rule=27.0`, `model=0.0061`)
  - `dev.imranr.obtainium.fdroid`: **`High risk (70.0)` → `No major indicators found (16.2)`** (`rule=27.0`, `model=0.0004`)
  - `org.fossify.calendar`: **failed download** (`TimeoutError: The read operation timed out`) — not substituted.
- **High risk:** **2 / 29** (`org.kde.kdeconnect_tp`, `org.koreader.launcher.fdroid`)
- **Median scan time:** 8.70s · **Worst:** 32.83s · **Min:** 1.46s

| # | Package | Size (MB) | Band | Total | Rule | Model Prob | Non-zero Feats | Time (s) | Forced Combo | Partial | Hidden Guard | Triggered Rules |
| ---: | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- | --- |
| 1 | `org.fdroid.fdroid` | 12.18 | No major indicators found | 19.8 | 33.0 | 0.0006 | 30 | 17.27 | — | False | False | PERM_INSTALL_PACKAGES, PERM_CAMERA, PERM_RECEIVE_BOOT, PERM_INTERNET |
| 2 | `net.gsantner.markor` | 11.3 | No major indicators found | 14.1 | 22.0 | 0.0225 | 9 | 9.85 | — | False | False | PERM_INSTALL_PACKAGES, PERM_INTERNET |
| 3 | `com.aurora.store` | 8.93 | No major indicators found | 34.2 | 57.0 | 0.0014 | 20 | 16.14 | — | False | False | PERM_INSTALL_PACKAGES, PERM_DEVICE_ADMIN, API_SHELL_EXEC, PERM_RECEIVE_BOOT, PERM_INTERNET |
| 4 | `org.schabi.newpipe` | 16.19 | No major indicators found | 23.4 | 39.0 | 0.0008 | 22 | 14.83 | — | False | False | PERM_OVERLAY, API_SHELL_EXEC, PERM_RECEIVE_BOOT, PERM_INTERNET |
| 5 | `com.fsck.k9` | 10.67 | No major indicators found | 12.8 | 21.0 | 0.0035 | 25 | 14.5 | — | False | False | PERM_READ_CONTACTS, PERM_CAMERA, PERM_RECEIVE_BOOT, PERM_INTERNET |
| 6 | `org.briarproject.briar.android` | 48.34 | No major indicators found | 17.5 | 13.0 | 0.2433 | 18 | 9.0 | — | False | False | PERM_CAMERA, PERM_RECEIVE_BOOT, PERM_INTERNET |
| 7 | `org.kde.kdeconnect_tp` | 7.02 | High risk | 70.0 | 100.0 | 0.0255 | 46 | 8.62 | COMBO_ACCESSIBILITY_OVERLAY | False | False | COMBO_ACCESSIBILITY_OVERLAY, COMBO_ACCESSIBILITY_SMS, COMBO_SMS_NETWORK, COMBO_NOTIF_SMS_NET, COMBO_INSTALL_RISKY, PERM_ACCESSIBILITY, PERM_NOTIFICATION_LISTENER, PERM_READ_SMS… |
| 8 | `org.videolan.vlc` | 49.08 | No major indicators found | 22.2 | 37.0 | 0.0002 | 35 | 32.83 | — | False | False | PERM_OVERLAY, PERM_RECORD_AUDIO, PERM_RECEIVE_BOOT, PERM_INTERNET |
| 9 | `com.beemdevelopment.aegis` | 6.55 | No major indicators found | 14.0 | 23.0 | 0.0048 | 21 | 5.03 | — | False | False | API_SHELL_EXEC, PERM_CAMERA, PERM_RECEIVE_BOOT |
| 10 | `org.koreader.launcher.fdroid` | 29.29 | High risk | 70.0 | 83.0 | 0.0009 | 23 | 1.46 | COMBO_HIDDEN_PAYLOAD_NET | False | True | COMBO_HIDDEN_PAYLOAD_NET, DEEP_HIDDEN_PAYLOAD, API_SHELL_EXEC, PERM_INTERNET |
| 11 | `de.danoeh.antennapod` | 15.82 | No major indicators found | 4.3 | 7.0 | 0.0033 | 22 | 8.37 | — | False | False | PERM_RECEIVE_BOOT, PERM_INTERNET |
| 12 | `org.tasks` | 25.03 | No major indicators found | 17.6 | 25.0 | 0.0659 | 18 | 13.65 | — | False | False | API_SHELL_EXEC, PERM_LOCATION, PERM_RECEIVE_BOOT, PERM_INTERNET |
| 13 | `org.transdroid.lite` | 3.5 | No major indicators found | 4.2 | 7.0 | 0.0007 | 30 | 2.96 | — | False | False | PERM_RECEIVE_BOOT, PERM_INTERNET |
| 14 | `com.kunzisoft.keepass.libre` | 15.61 | No major indicators found | 9.0 | 12.0 | 0.0437 | 4 | 18.75 | — | False | False | API_SHELL_EXEC |
| 15 | `org.secuso.privacyfriendlydicer` | 2.77 | No major indicators found | 10.2 | 17.0 | 0.0001 | 24 | 2.64 | — | False | False | API_DYNAMIC_CODE, PERM_RECEIVE_BOOT |
| 16 | `org.secuso.privacyfriendlynotes` | 8.09 | No major indicators found | 12.9 | 21.0 | 0.0078 | 13 | 10.05 | — | False | False | PERM_RECORD_AUDIO, PERM_CAMERA, PERM_RECEIVE_BOOT |
| 17 | `de.ccc.events.badge.card10` | 3.7 | No major indicators found | 7.8 | 13.0 | 0.0014 | 29 | 6.38 | — | False | False | PERM_LOCATION, PERM_RECEIVE_BOOT, PERM_INTERNET |
| 18 | `org.breezyweather` | 19.93 | No major indicators found | 10.0 | 13.0 | 0.0557 | 23 | 10.45 | — | False | False | PERM_LOCATION, PERM_RECEIVE_BOOT, PERM_INTERNET |
| 19 | `org.localsend.localsend_app` | 44.72 | No major indicators found | 16.4 | 27.0 | 0.0061 | 22 | 3.75 | — | False | False | PERM_INSTALL_PACKAGES, PERM_RECEIVE_BOOT, PERM_INTERNET |
| 20 | `com.looker.droidify` | 5.72 | No major indicators found | 29.1 | 45.0 | 0.053 | 20 | 7.06 | — | False | False | PERM_INSTALL_PACKAGES, API_SHELL_EXEC, PERM_CAMERA, PERM_RECEIVE_BOOT, PERM_INTERNET |
| 21 | `com.github.libretube` | 8.82 | No major indicators found | 4.4 | 7.0 | 0.0063 | 18 | 8.64 | — | False | False | PERM_RECEIVE_BOOT, PERM_INTERNET |
| 22 | `org.openhab.habdroid` | 7.92 | No major indicators found | 17.9 | 29.0 | 0.0133 | 28 | 9.03 | — | False | False | PERM_RECORD_AUDIO, PERM_LOCATION, PERM_CAMERA, PERM_RECEIVE_BOOT, PERM_INTERNET |
| 23 | `com.amaze.filemanager` | 12.15 | No major indicators found | 21.3 | 34.0 | 0.0233 | 29 | 8.7 | — | False | False | PERM_INSTALL_PACKAGES, API_SHELL_EXEC, PERM_INTERNET |
| 24 | `dev.imranr.obtainium.fdroid` | 33.01 | No major indicators found | 16.2 | 27.0 | 0.0004 | 33 | 3.2 | — | False | False | PERM_INSTALL_PACKAGES, PERM_RECEIVE_BOOT, PERM_INTERNET |
| 25 | `org.fossify.gallery` | 36.76 | No major indicators found | 10.4 | 17.0 | 0.0063 | 22 | 8.81 | — | False | False | API_SHELL_EXEC, PERM_RECEIVE_BOOT |
| 26 | `org.fossify.math` | 6.72 | No major indicators found | 9.0 | 12.0 | 0.0452 | 8 | 5.52 | — | False | False | API_SHELL_EXEC |
| 27 | `org.fossify.notes` | 9.09 | No major indicators found | 10.6 | 17.0 | 0.009 | 13 | 5.93 | — | False | False | API_SHELL_EXEC, PERM_RECEIVE_BOOT |
| 29 | `org.fossify.contacts` | 8.2 | No major indicators found | 15.6 | 25.0 | 0.0164 | 15 | 9.56 | — | False | False | API_SHELL_EXEC, PERM_READ_CONTACTS, PERM_RECEIVE_BOOT |
| 30 | `org.fossify.filemanager` | 9.57 | No major indicators found | 19.4 | 32.0 | 0.0061 | 16 | 7.59 | — | False | False | PERM_INSTALL_PACKAGES, API_SHELL_EXEC |

### Failed Download (Not Substituted)
- `org.fossify.calendar`: `TimeoutError: The read operation timed out`

### Exact Triggers for Every High Risk (2 / 29)
- **`org.kde.kdeconnect_tp`** (`High risk`, `total=70.0`, `rule=100.0`, `model=0.0255`, `forced=COMBO_ACCESSIBILITY_OVERLAY`): triggered `['COMBO_ACCESSIBILITY_OVERLAY', 'COMBO_ACCESSIBILITY_SMS', 'COMBO_SMS_NETWORK', 'COMBO_NOTIF_SMS_NET', 'COMBO_INSTALL_RISKY', 'PERM_ACCESSIBILITY', 'PERM_NOTIFICATION_LISTENER', 'PERM_READ_SMS', 'PERM_OVERLAY', 'PERM_INSTALL_PACKAGES', 'PERM_RECEIVE_SMS', 'PERM_SEND_SMS', 'DEEP_SOURCE_SINK', 'PERM_CALL_LOG', 'PERM_RECORD_AUDIO', 'PERM_READ_CONTACTS', 'PERM_LOCATION', 'PERM_CAMERA', 'PERM_RECEIVE_BOOT', 'PERM_INTERNET']` · hidden evidence: `['reflection:Ljava/lang/Class;->forName']`
- **`org.koreader.launcher.fdroid`** (`High risk`, `total=70.0`, `rule=83.0`, `model=0.0009`, `forced=COMBO_HIDDEN_PAYLOAD_NET`, `hidden_guard=True`): triggered `['COMBO_HIDDEN_PAYLOAD_NET', 'DEEP_HIDDEN_PAYLOAD', 'API_SHELL_EXEC', 'PERM_INTERNET']` · hidden evidence: `['high_entropy_asset:assets/module/koreader.7z', 'dynamic_load:Ljava/lang/System;->loadLibrary', 'reflection:Ljava/lang/Class;->forName']`

---

## B. Fixed 15-App F-Droid Holdout (12 / 15 Completed, 3 Failed)
- **Band distribution:** {'No major indicators found': 10, 'High risk': 1, 'Needs review': 1}
- **High risk:** **1 / 12** (`org.fossify.messages`)
- **Needs review:** **1 / 12** (`org.fossify.phone`)
- **No major indicators found:** **10 / 12**
- **Median scan time:** 6.10s · **Worst:** 12.04s · **Min:** 2.09s
- **Note on mirrors:** apps `01–07` ran via `f-droid.org`; apps `08–15` ran via official F-Droid mirror `mirror.cyberbits.eu/fdroid/repo/` after `f-droid.org` throttled.

| # | Package | Size (MB) | Band | Total | Rule | Model Prob | Non-zero Feats | Time (s) | Forced Combo | Partial | Hidden Guard | Triggered Rules |
| ---: | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- | --- |
| 1 | `org.fossify.clock` | 8.69 | No major indicators found | 22.3 | 37.0 | 0.0018 | 16 | 6.65 | — | False | False | PERM_OVERLAY, API_SHELL_EXEC, PERM_RECEIVE_BOOT |
| 2 | `org.fossify.musicplayer` | 10.6 | No major indicators found | 7.2 | 12.0 | 0.0003 | 22 | 8.7 | — | False | False | API_SHELL_EXEC |
| 3 | `org.fossify.voicerecorder` | 6.97 | No major indicators found | 13.2 | 22.0 | 0.0007 | 15 | 6.14 | — | False | False | API_SHELL_EXEC, PERM_RECORD_AUDIO |
| 4 | `org.fossify.messages` | 6.48 | High risk | 70.0 | 100.0 | 0.158 | 33 | 6.02 | COMBO_SMS_NETWORK | False | False | COMBO_SMS_NETWORK, PERM_READ_SMS, PERM_RECEIVE_SMS, PERM_SEND_SMS, API_SHELL_EXEC, PERM_READ_CONTACTS, PERM_RECEIVE_BOOT |
| 5 | `org.fossify.phone` | 8.74 | Needs review | 36.0 | 60.0 | 0.0003 | 26 | 5.7 | — | False | False | PERM_OVERLAY, API_SHELL_EXEC, PERM_CALL_LOG, PERM_RECORD_AUDIO, PERM_READ_CONTACTS |
| 6 | `org.fossify.camera` | 9.79 | No major indicators found | 21.1 | 34.0 | 0.0181 | 17 | 6.06 | — | False | False | API_SHELL_EXEC, PERM_RECORD_AUDIO, PERM_LOCATION, PERM_CAMERA |
| 8 | `org.quantumbadger.redreader` | 9.11 | No major indicators found | 4.6 | 7.0 | 0.0092 | 16 | 8.33 | — | False | False | PERM_RECEIVE_BOOT, PERM_INTERNET |
| 10 | `com.ichi2.anki` | 41.93 | No major indicators found | 10.2 | 17.0 | 0.0009 | 27 | 12.04 | — | False | False | PERM_RECORD_AUDIO, PERM_RECEIVE_BOOT, PERM_INTERNET |
| 11 | `org.adaway` | 15.32 | No major indicators found | 24.2 | 39.0 | 0.021 | 27 | 5.47 | — | False | False | PERM_INSTALL_PACKAGES, API_SHELL_EXEC, PERM_RECEIVE_BOOT, PERM_INTERNET |
| 12 | `org.secuso.privacyfriendlytodolist` | 8.35 | No major indicators found | 3.1 | 5.0 | 0.0024 | 11 | 10.58 | — | False | False | PERM_RECEIVE_BOOT |
| 13 | `com.darkempire78.opencalculator` | 2.25 | No major indicators found | 12.0 | 20.0 | 0.0013 | 18 | 2.09 | — | False | False | PERM_OVERLAY |
| 14 | `net.nurik.roman.muzei` | 5.33 | No major indicators found | 4.2 | 7.0 | 0.0015 | 24 | 4.89 | — | False | False | PERM_RECEIVE_BOOT, PERM_INTERNET |

### Failed Downloads (Not Substituted)
- `org.fossify.draw`: `HTTPError: HTTP Error 404: Not Found`
- `com.wireguard.android`: `HTTPError: HTTP Error 404: Not Found`
- `org.secuso.privacyfriendlyqrcodegenerator`: `HTTPError: HTTP Error 404: Not Found`

### Exact Triggers for Every Non-Lowest-Band Result (2 / 12)
- **`org.fossify.messages`** (`High risk`, `total=70.0`, `rule=100.0`, `model=0.158`, `forced=COMBO_SMS_NETWORK`): triggered `['COMBO_SMS_NETWORK', 'PERM_READ_SMS', 'PERM_RECEIVE_SMS', 'PERM_SEND_SMS', 'API_SHELL_EXEC', 'PERM_READ_CONTACTS', 'PERM_RECEIVE_BOOT']` (legitimate SMS messenger; note it declares SMS permissions + network-capable code path)
- **`org.fossify.phone`** (`Needs review`, `total=36.0`, `rule=60.0`, `model=0.0003`, `forced=None`): triggered `['PERM_OVERLAY', 'API_SHELL_EXEC', 'PERM_CALL_LOG', 'PERM_RECORD_AUDIO', 'PERM_READ_CONTACTS']` (legitimate dialer/phone app)

---

## C. Separate Retry of the 4 Failed Downloads (No Substitutions)
| Package | Prior Failure | Retry Outcome | Root Cause / Details |
| --- | --- | --- | --- |
| `org.fossify.calendar` | `TimeoutError` (`f-droid.org`) | **`No major indicators found` (`15.0`)** | Completed via `mirror.cyberbits.eu/fdroid/repo/org.fossify.calendar_25.apk` (`7.85 MB`, `6.93s`, `rule=25.0`, `model_available=True`, `model=0.001`, `feats=20`, rules: `API_SHELL_EXEC`, `PERM_READ_CONTACTS`, `PERM_RECEIVE_BOOT`). Deleted after scan. |
| `org.fossify.draw` | `HTTP 404` | **Failed (`API HTTP 404`)** | `https://f-droid.org/api/v1/packages/org.fossify.draw` returned `404 Not Found` (package ID not present in F-Droid main repo index). |
| `com.wireguard.android` | `HTTP 404` | **Failed (`API HTTP 404`)** | `https://f-droid.org/api/v1/packages/com.wireguard.android` returned `404 Not Found` (not published in F-Droid main repo). |
| `org.secuso.privacyfriendlyqrcodegenerator` | `HTTP 404` | **Failed (`API HTTP 404`)** | `https://f-droid.org/api/v1/packages/org.secuso.privacyfriendlyqrcodegenerator` returned `404 Not Found` (package ID not present in F-Droid main repo index). |
