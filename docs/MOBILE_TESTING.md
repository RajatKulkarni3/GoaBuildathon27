# Mobile Testing Checklist — Vigil (Android Client)

> No physical Android phone was connected during automated development, so physical-device checks below are marked **Pending manual test**.

## Automated Checks Run
- [x] `AndroidManifest.xml` adds `ACTION_SEND` share-to-scan intent filter for `application/vnd.android.package-archive` without requesting `REQUEST_INSTALL_PACKAGES`.
- [x] `MainActivity.java` registers `ShareToScanPlugin.java`, handles `ACTION_SEND` (`EXTRA_STREAM`) on launch (`onCreate`) and `onNewIntent`, cleans stale `cache/shared_scans/` on startup, validates MIME/extension/size (≤ 100 MB)/ZIP magic, streams directly via `HttpURLConnection` (refusing unencrypted HTTP to public hosts), and deletes the cache copy in a `finally` block (or immediately on discard).
- [x] `CheckPage.tsx` shows a calm confirmation card (`Check this app` / `Cancel and delete copy`) when a shared APK arrives.
- [x] Release `src/main/res/xml/network_security_config.xml` stays strict (`localhost`/`127.0.0.1` only); `src/debug/res/xml/network_security_config.xml` permits cleartext HTTP on debug builds for local RFC1918 LAN Wi-Fi pairing (since Android XML does not support CIDR ranges/wildcards).
- [x] `ConnectionPage.tsx` generates a scannable pairing QR code (`qrcode`) encoding `{"url":"...","code":"..."}` and supports camera QR scanning (`BarcodeDetector` with paste fallback).
- [ ] `make android-debug` was previously reported successful on the Linux host (not re-run in this Windows checkout; Android SDK / JDK 21 are absent here — re-run `make android-debug` to verify compiling the new Java plugin).
- [ ] Playwright E2E (`npm run test:e2e`) was previously reported passing on Linux (not re-run in this Windows checkout).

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
