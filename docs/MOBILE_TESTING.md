# Mobile Testing Checklist — Vigil (Android Client)

> No physical Android phone was connected during automated development, so physical-device checks below are marked **Pending manual test**.

## Automated Checks Run
- [x] `AndroidManifest.xml` adds `ACTION_SEND` share-to-scan intent filter for `application/vnd.android.package-archive` without requesting `REQUEST_INSTALL_PACKAGES`.
- [x] `network_security_config.xml` restricts cleartext HTTP to `localhost` and `127.0.0.1` only (**Android Wi-Fi mode is unsupported**; use USB mode via `./scripts/connect-usb.sh`).
- [x] `make android-debug` builds `frontend/android/app/build/outputs/apk/debug/app-debug.apk`.
- [x] Playwright mobile viewport (`390×844`) layout check passed.

## Manual Checklist on Real Android Phone
- [ ] **Install:** `adb install -r frontend/android/app/build/outputs/apk/debug/app-debug.apk`
- [ ] **USB connect:** run `./scripts/connect-usb.sh` and confirm green `Connected (apk-risk-analyser)` badge.
- [ ] **File picker:** tap `Choose an app file (.apk)` with a benign F-Droid APK and verify full report loads (record elapsed time).
- [ ] **100 MB upload test:** prove uploading a ~100 MB file succeeds or fails cleanly without crashing the WebView.
- [ ] **Share-to-scan:** share a benign `.apk` from WhatsApp or Files to `APK Risk Analyser` and verify it never tries to install or open the file.
- [ ] **Back button & safe areas:** confirm navigation, keyboard scrolling, and system font scaling work comfortably.
- [ ] **Backgrounding & lost connection:** unplug USB mid-scan and confirm calm offline banner + `Retry` button appear.
- [ ] **Cache deletion:** verify no temporary APK copy remains in app cache after upload (success or failure).
- [ ] **Share / export:** tap `Send to someone I trust` and confirm Android share sheet opens with plain-language summary.
- [ ] **Non-technical user test (3+ participants):** observe whether participants can state what to do within 10 seconds of reading a verdict; record every confusion below.
