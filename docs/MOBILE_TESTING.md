# Mobile Testing Checklist

Not implemented yet (Stage A setup only). In Stage B this document will hold the real-phone manual checklist (install, connect, share-to-scan, file pick, back button, backgrounding, lost connection, cache deletion, export).

## Stage A USB Hello-World Check
- [ ] Debug APK installs on Android device via `adb install`
- [ ] `./scripts/connect-usb.sh` forwards `tcp:8000` cleanly
- [ ] App shell opens and displays the `/health` response from the computer
