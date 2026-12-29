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
