"""Five deep static analysers feeding rules & evidence (never altering Drebin model columns).

Analysers:
1. Library separation (known third-party SDK prefixes vs app code)
2. Hidden payloads (embedded APK/DEX by magic bytes, high entropy, packers, reflection, dynamic load)
3. Impersonation check (package/app name/icon hash/cert SHA-256 vs verified-source registry)
4. Call-graph reachability (entry points -> sensitive APIs; static path indicator)
5. Source-to-sink heuristics (SMS/contacts/notifications -> network/SMS sending co-occurrence)
"""

from __future__ import annotations

import re
from collections import deque
from pathlib import Path
from typing import Any

import yaml

from app.analysis.schemas import (
    CallPathEvidence,
    DeepAnalysisResult,
    ExtractionResult,
    HiddenPayloadEvidence,
    ImpersonationCheckResult,
    LibrarySummary,
    SourceSinkIndicator,
)

# Well-known benign/common third-party library package prefixes
KNOWN_LIBRARY_PREFIXES: tuple[tuple[str, str], ...] = (
    ("Landroid/support/", "Android Support Library"),
    ("Landroidx/", "AndroidX"),
    ("Lkotlin/", "Kotlin stdlib"),
    ("Lkotlinx/", "Kotlinx"),
    ("Lcom/google/android/gms/", "Google Play Services"),
    ("Lcom/google/firebase/", "Firebase"),
    ("Lcom/google/gson/", "Gson"),
    ("Lcom/google/common/", "Guava"),
    ("Lcom/squareup/okhttp", "OkHttp"),
    ("Lokhttp3/", "OkHttp3"),
    ("Lretrofit2/", "Retrofit"),
    ("Lcom/bumptech/glide/", "Glide"),
    ("Lcom/facebook/", "Facebook SDK"),
    ("Lorg/apache/", "Apache Commons/HTTP"),
    ("Lio/reactivex/", "RxJava"),
    ("Lorg/json/", "org.json"),
    ("Lorg/slf4j/", "SLF4J"),
    ("Lcom/getcapacitor/", "Capacitor"),
    ("Lorg/apache/cordova/", "Cordova"),
)

# Known packer/protector class/file markers
PACKER_MARKERS: dict[str, str] = {
    "com/secneo/": "Bangcle/SecNeo packer marker",
    "com/qihoo/": "Qihoo 360 packer marker",
    "com/tencent/StubShell": "Tencent Legu packer marker",
    "com/ijiami/": "iJiami packer marker",
    "com/alibaba/wireless/security": "Alibaba protector marker",
    "s/h/e/l/l/": "Shell stub loader marker",
    "libjiagu": "360 Jiagu native packer library",
    "libsecexe": "Bangcle native packer library",
    "libdexprotector": "DexProtector native library",
}

REFLECTION_APIS = (
    "Ljava/lang/Class;->forName",
    "Ljava/lang/reflect/Method;->invoke",
    "Ljava/lang/Class;->getDeclaredMethod",
    "Ljava/lang/Class;->getMethod",
)

DYNAMIC_LOAD_APIS = (
    "Ldalvik/system/DexClassLoader;",
    "Ldalvik/system/PathClassLoader;",
    "Ldalvik/system/InMemoryDexClassLoader;",
    "Ljava/lang/Runtime;->load",
    "Ljava/lang/System;->loadLibrary",
)

SENSITIVE_APIS: tuple[tuple[str, str], ...] = (
    ("Landroid/telephony/SmsManager;->sendTextMessage", "Send SMS"),
    ("Landroid/telephony/SmsManager;->sendMultipartTextMessage", "Send multipart SMS"),
    ("Landroid/telephony/TelephonyManager;->getDeviceId", "Read device identifier"),
    ("Landroid/telephony/TelephonyManager;->getSubscriberId", "Read SIM subscriber ID"),
    ("Landroid/content/ContentResolver;->query", "Query contacts/SMS/content provider"),
    ("Landroid/accessibilityservice/AccessibilityService", "Accessibility automation"),
    ("Ldalvik/system/DexClassLoader", "Dynamic code loading"),
    ("Ljava/lang/Runtime;->exec", "Execute shell command"),
    ("Ljava/net/HttpURLConnection;", "Network HTTP connection"),
    ("Landroid/provider/Settings$Secure;->getString", "Read secure device settings"),
)

SOURCE_APIS: dict[str, tuple[str, ...]] = {
    "SMS": (
        "Landroid/telephony/SmsMessage;->getMessageBody",
        "Landroid/telephony/SmsMessage;->createFromPdu",
        "content://sms",
        "android.provider.Telephony.SMS_RECEIVED",
    ),
    "Contacts": (
        "Landroid/provider/ContactsContract",
        "Landroid/content/ContentResolver;->query",
    ),
    "Notifications": (
        "Landroid/service/notification/StatusBarNotification;",
        "Landroid/service/notification/NotificationListenerService",
    ),
    "Device/Call info": (
        "Landroid/telephony/TelephonyManager;->getDeviceId",
        "Landroid/telephony/TelephonyManager;->getLine1Number",
        "Landroid/provider/CallLog",
    ),
}

SINK_APIS: dict[str, tuple[str, ...]] = {
    "Outgoing SMS": (
        "Landroid/telephony/SmsManager;->sendTextMessage",
        "Landroid/telephony/SmsManager;->sendMultipartTextMessage",
        "Landroid/telephony/SmsManager;->sendDataMessage",
    ),
    "Network": (
        "Ljava/net/HttpURLConnection",
        "Lokhttp3/OkHttpClient",
        "Lorg/apache/http/client",
        "Ljava/net/URL;->openConnection",
        "Ljava/net/Socket;",
    ),
}


def analyse_libraries(classes: list[str]) -> LibrarySummary:
    """Separate known third-party SDK classes from app-owned classes."""
    detected: dict[str, int] = {}
    lib_count = 0
    for cls in classes:
        matched_lib = None
        for prefix, label in KNOWN_LIBRARY_PREFIXES:
            if cls.startswith(prefix):
                matched_lib = label
                break
        if matched_lib:
            lib_count += 1
            detected[matched_lib] = detected.get(matched_lib, 0) + 1
    total = len(classes)
    app_count = max(total - lib_count, 0)
    top_libs = [k for k, _ in sorted(detected.items(), key=lambda item: -item[1])[:20]]
    return LibrarySummary(
        total_classes=total,
        app_classes=app_count,
        library_classes=lib_count,
        detected_libraries=top_libs,
    )


def analyse_hidden_payloads(
    extraction: ExtractionResult,
    zip_entries: list[dict[str, Any]],
) -> tuple[list[HiddenPayloadEvidence], bool]:
    """Detect embedded APKs/DEXs (by magic bytes), high-entropy assets, packers, reflection, dynamic load."""
    evidence: list[HiddenPayloadEvidence] = []
    hidden_code_signals = False

    for entry in zip_entries:
        name = str(entry.get("name", ""))
        lower = name.lower()
        size = int(entry.get("size", 0) or 0)
        magic_hex = str(entry.get("magic_hex", "")).lower()
        entropy = float(entry.get("entropy", 0.0) or 0.0)

        # Embedded DEX by magic bytes ('dex\n03' -> 6465780a3033) outside root
        if magic_hex.startswith("6465780a") and ("/" in name):
            hidden_code_signals = True
            evidence.append(
                HiddenPayloadEvidence(
                    kind="embedded_dex",
                    location=name,
                    detail="Contains a hidden Android code file (DEX) detected by file signature.",
                )
            )
        # Embedded APK/ZIP by magic bytes (PK\x03\x04) in assets or raw resources
        elif magic_hex.startswith("504b0304") and (
            lower.startswith("assets/") or lower.startswith("res/raw/")
        ):
            if lower.endswith((".apk", ".dex", ".jar", ".bin", ".dat", ".enc", ".zip")):
                hidden_code_signals = True
            evidence.append(
                HiddenPayloadEvidence(
                    kind="embedded_apk",
                    location=name,
                    detail="Contains an embedded archive/package inside app assets or resources.",
                )
            )
        # High entropy blobs in assets/raw (possible encrypted payload)
        # Exclude standard compressed media/font formats and gzip streams (magic 1f8b, matching .gz),
        # while disguised DEX/APK checks ALWAYS run first above regardless of extension.
        elif (
            (lower.startswith("assets/") or lower.startswith("res/raw/"))
            and size >= 32768
            and entropy >= 7.75
            and not magic_hex.startswith("1f8b")
            and not lower.endswith(
                (
                    ".png",
                    ".jpg",
                    ".jpeg",
                    ".gif",
                    ".webp",
                    ".mp3",
                    ".mp4",
                    ".m4a",
                    ".aac",
                    ".flac",
                    ".ogg",
                    ".webm",
                    ".ttf",
                    ".otf",
                    ".woff",
                    ".woff2",
                    ".gz",
                )
            )
        ):
            hidden_code_signals = True
            evidence.append(
                HiddenPayloadEvidence(
                    kind="high_entropy_asset",
                    location=name,
                    detail=f"Asset file looks heavily compressed or encrypted (entropy {entropy:.2f}/8.0, {size:,} bytes).",
                    entropy=entropy,
                )
            )

        # Packer marker in native libs / filenames
        for marker, label in PACKER_MARKERS.items():
            if marker.lower() in lower:
                hidden_code_signals = True
                evidence.append(
                    HiddenPayloadEvidence(
                        kind="packer_marker",
                        location=name,
                        detail=label,
                    )
                )
                break

    # Packer marker in class names
    for cls in extraction.classes:
        for marker, label in PACKER_MARKERS.items():
            if marker.lower() in cls.lower():
                hidden_code_signals = True
                evidence.append(
                    HiddenPayloadEvidence(
                        kind="packer_marker",
                        location=cls,
                        detail=label,
                    )
                )
                break
        if len(evidence) >= 25:
            break

    # Dynamic code loading APIs (ignore benign System.loadLibrary alone for hidden flag)
    for api in extraction.api_calls:
        if any(
            k in api
            for k in ("Ldalvik/system/DexClassLoader", "Ldalvik/system/InMemoryDexClassLoader")
        ):
            hidden_code_signals = True
            evidence.append(
                HiddenPayloadEvidence(
                    kind="dynamic_load",
                    location=api,
                    detail="App can load extra program code at runtime after installation.",
                )
            )
            break
    else:
        for api in extraction.api_calls:
            if any(k in api for k in DYNAMIC_LOAD_APIS):
                evidence.append(
                    HiddenPayloadEvidence(
                        kind="dynamic_load",
                        location=api,
                        detail="References dynamic class or native library loading API.",
                    )
                )
                break

    # Reflection APIs (common in obfuscated/evasive apps, also used by libraries)
    matched_reflection = [a for a in extraction.api_calls if any(r in a for r in REFLECTION_APIS)]
    if matched_reflection:
        evidence.append(
            HiddenPayloadEvidence(
                kind="reflection",
                location=matched_reflection[0],
                detail=f"Uses Java reflection ({len(matched_reflection)} matching API call(s)), which can hide which actions run.",
            )
        )

    return evidence[:30], hidden_code_signals


def _load_registry_with_policy(
    registry_path: Path | None,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    if registry_path is None or not registry_path.is_file():
        return [], {}
    raw = yaml.safe_load(registry_path.read_text(encoding="utf-8")) or {}
    return list(raw.get("apps", [])), dict(raw.get("validation_policy") or {})


def analyse_impersonation(
    extraction: ExtractionResult,
    registry_path: Path | None = None,
) -> ImpersonationCheckResult:
    """Compare app name, package name, icon hash, and signing cert against verified-source registry.

    Never invents certificate hashes: entries without verified cert_sha256 report partial verification
    and apply deterministic fallback rules from `validation_policy`.
    """
    entries, policy = _load_registry_with_policy(registry_path)
    if not entries:
        return ImpersonationCheckResult(
            status="could_not_analyse",
            note="Local impersonation registry is empty or not found.",
        )

    flag_lookalike = bool(policy.get("flag_lookalike_package_mismatch", True))
    use_word_boundary = str(policy.get("match_mode", "word_boundary")) == "word_boundary"
    unverified_status = str(policy.get("when_cert_unverified", "partial"))
    if unverified_status not in {"ok", "partial", "could_not_analyse", "not_run"}:
        unverified_status = "partial"

    app_name = (extraction.app_name or "").strip().lower()
    pkg = (extraction.package_name or "").strip().lower()
    cert = (extraction.cert_sha256 or "").strip().lower()
    icon = (extraction.icon_sha256 or "").strip().lower()

    for entry in entries:
        brand = str(entry.get("brand", ""))
        official_pkg = str(entry.get("package_name", "")).strip().lower()
        aliases = [str(a).strip().lower() for a in entry.get("name_aliases", [])]
        official_cert = (
            str(entry.get("cert_sha256")).strip().lower() if entry.get("cert_sha256") else ""
        )
        official_icon = (
            str(entry.get("icon_sha256")).strip().lower() if entry.get("icon_sha256") else ""
        )

        if use_word_boundary:
            name_match = bool(
                app_name
                and any(
                    alias and re.search(rf"\b{re.escape(alias)}\b", app_name) for alias in aliases
                )
            )
        else:
            name_match = bool(app_name and any(alias and alias in app_name for alias in aliases))
        pkg_match = bool(pkg and official_pkg and pkg == official_pkg)
        icon_match = bool(icon and official_icon and icon == official_icon)

        if not (name_match or pkg_match or icon_match):
            continue

        reason_parts = []
        if name_match:
            reason_parts.append(f"name resembles '{brand}'")
        if pkg_match:
            reason_parts.append(f"uses official package '{official_pkg}'")
        if icon_match:
            reason_parts.append("icon matches registered hash")
        match_reason = ", ".join(reason_parts)

        # Certificate comparison ONLY when official cert hash is genuinely recorded in registry
        if official_cert:
            if cert and cert != official_cert:
                return ImpersonationCheckResult(
                    status="ok",
                    matched_brand=brand,
                    matched_package=official_pkg,
                    match_reason=match_reason,
                    cert_mismatch=True,
                    cert_verified_in_registry=True,
                    note=(
                        f"Critical mismatch: app {match_reason}, but its signing certificate "
                        f"does NOT match the verified certificate for {brand}."
                    ),
                )
            if cert and cert == official_cert:
                return ImpersonationCheckResult(
                    status="ok",
                    matched_brand=brand,
                    matched_package=official_pkg,
                    match_reason=match_reason,
                    cert_mismatch=False,
                    cert_verified_in_registry=True,
                    note=f"Signing certificate matches the verified registry entry for {brand}.",
                )

        # Lookalike package name mismatch (e.g., claims SBI/electricity name with unrelated package)
        if flag_lookalike and name_match and official_pkg and pkg and pkg != official_pkg:
            return ImpersonationCheckResult(
                status="ok",
                matched_brand=brand,
                matched_package=official_pkg,
                match_reason=match_reason,
                cert_mismatch=True,
                cert_verified_in_registry=bool(official_cert),
                note=(
                    f"App name resembles {brand} (official package: {official_pkg}), "
                    f"but this file uses a different package ({extraction.package_name}). "
                    "Note: official certificate SHA-256 is not yet recorded in the local registry."
                    if not official_cert
                    else f"App name resembles {brand} (official package: {official_pkg}), "
                    f"but this file uses a different package ({extraction.package_name})."
                ),
            )

        return ImpersonationCheckResult(
            status=unverified_status,  # type: ignore[arg-type]
            matched_brand=brand,
            matched_package=official_pkg,
            match_reason=match_reason,
            cert_mismatch=False,
            cert_verified_in_registry=False,
            note=(
                f"Matches {brand} ({match_reason}), but official certificate SHA-256 is not yet "
                "verified in the local registry. Always confirm via the official app store."
            ),
        )

    return ImpersonationCheckResult(
        status="ok",
        note="No impersonation match found against the local verified-sources registry.",
    )


def analyse_reachability(
    extraction: ExtractionResult,
    method_api_map: dict[str, list[str]],
    max_depth: int = 4,
) -> tuple[list[CallPathEvidence], str]:
    """Check whether app entry points can reach sensitive APIs (bounded BFS up to max_depth).

    Returns static reachability indicators with honest caveats.
    """
    if not method_api_map:
        status = "could_not_analyse" if extraction.partial else "ok"
        return [], status

    entry_classes = set()
    for comp in extraction.activities + extraction.services + extraction.receivers:
        if comp:
            entry_classes.add("L" + comp.replace(".", "/") + ";")

    entry_methods = [
        method_sig
        for method_sig in method_api_map
        if not any(method_sig.split("->", 1)[0].startswith(p) for p, _ in KNOWN_LIBRARY_PREFIXES)
        and (
            method_sig.split("->", 1)[0] in entry_classes
            or any(
                method_sig.split("->", 1)[0].endswith(name.replace(".", "/") + ";")
                for name in ("Receiver", "Service", "Activity")
            )
        )
    ]

    paths: list[CallPathEvidence] = []
    seen: set[tuple[str, str]] = set()

    for start_method in entry_methods:
        queue: deque[tuple[str, list[str]]] = deque([(start_method, [start_method])])
        visited: set[str] = {start_method}
        while queue:
            current, path = queue.popleft()
            if len(path) - 1 >= max_depth:
                continue
            for call in method_api_map.get(current, []):
                matched_sensitive = None
                for api_sig, label in SENSITIVE_APIS:
                    if api_sig in call:
                        matched_sensitive = (label, call)
                        break
                if matched_sensitive is not None:
                    label, target = matched_sensitive
                    key = (start_method, label)
                    if key not in seen:
                        seen.add(key)
                        paths.append(
                            CallPathEvidence(
                                entry_point=start_method,
                                sensitive_api=f"{label} ({target})",
                                path=[*path, target],
                            )
                        )
                        if len(paths) >= 20:
                            return paths, "ok"
                if call in method_api_map and call not in visited:
                    visited.add(call)
                    queue.append((call, [*path, call]))

    return paths, "ok"


def analyse_source_to_sink(
    extraction: ExtractionResult,
    method_api_map: dict[str, list[str]],
) -> tuple[list[SourceSinkIndicator], str]:
    """Heuristic source-to-sink co-occurrence detector inside app-owned methods."""
    indicators: list[SourceSinkIndicator] = []
    seen: set[tuple[str, str, str]] = set()

    for method_sig, calls in method_api_map.items():
        cls_name = method_sig.split("->", 1)[0]
        if any(cls_name.startswith(prefix) for prefix, _ in KNOWN_LIBRARY_PREFIXES):
            continue
        joined = " | ".join(calls)
        matched_sources: list[tuple[str, str]] = []
        matched_sinks: list[tuple[str, str]] = []

        for src_cat, src_apis in SOURCE_APIS.items():
            for api in src_apis:
                if api in joined:
                    matched_sources.append((src_cat, api))
                    break

        for sink_cat, sink_apis in SINK_APIS.items():
            for api in sink_apis:
                if api in joined:
                    matched_sinks.append((sink_cat, api))
                    break

        for src_cat, src_api in matched_sources:
            for sink_cat, sink_api in matched_sinks:
                key = (src_cat, sink_cat, method_sig)
                if key in seen:
                    continue
                seen.add(key)
                indicators.append(
                    SourceSinkIndicator(
                        source_category=src_cat,
                        source_api=src_api,
                        sink_category=sink_cat,
                        sink_api=sink_api,
                        via_method=method_sig,
                        confidence="medium",
                    )
                )
        if len(indicators) >= 15:
            break

    # Cross-class coarse fallback when app declares SMS read + network/SMS send permissions/APIs
    if not indicators and extraction.api_calls:
        has_sms_src = any(
            api in extraction.api_calls
            for api in (
                "Landroid/telephony/SmsMessage;->getMessageBody",
                "Landroid/telephony/SmsMessage;->createFromPdu",
            )
        ) or ("android.permission.READ_SMS" in extraction.permissions)
        has_sms_sink = any("SmsManager;->send" in a for a in extraction.api_calls)
        has_net_sink = any(
            "HttpURLConnection" in a or "OkHttpClient" in a for a in extraction.api_calls
        )
        if has_sms_src and (has_sms_sink or has_net_sink):
            indicators.append(
                SourceSinkIndicator(
                    source_category="SMS",
                    source_api="READ_SMS / SmsMessage",
                    sink_category="Outgoing SMS" if has_sms_sink else "Network",
                    sink_api="SmsManager.send*" if has_sms_sink else "HTTP client API",
                    via_method="app-wide co-occurrence",
                    confidence="low",
                    disclaimer=(
                        "App-wide heuristic only (not method-level taint analysis). "
                        "Shows the code has both pieces, not that it forwards your messages."
                    ),
                )
            )

    status = "could_not_analyse" if extraction.partial and not method_api_map else "ok"
    return indicators, status


def run_deep_analysis(
    extraction: ExtractionResult,
    zip_entries: list[dict[str, Any]] | None = None,
    method_api_map: dict[str, list[str]] | None = None,
    registry_path: Path | None = None,
) -> DeepAnalysisResult:
    """Execute all five deep static analysers with safe defaults."""
    entries = zip_entries or []
    mmap = method_api_map or {}

    libraries = analyse_libraries(extraction.classes)
    hidden_payloads, has_hidden = analyse_hidden_payloads(extraction, entries)
    impersonation = analyse_impersonation(extraction, registry_path)
    reachable_paths, reach_status = analyse_reachability(extraction, mmap)
    source_sink, ss_status = analyse_source_to_sink(extraction, mmap)

    if extraction.extractor_used == "zip_fallback":
        hidden_status = "could_not_analyse"
    elif extraction.partial and not entries:
        hidden_status = "partial"
    else:
        hidden_status = "ok"

    return DeepAnalysisResult(
        hidden_payloads_status=hidden_status,
        hidden_payloads=hidden_payloads,
        has_hidden_code_signals=has_hidden,
        impersonation_status=impersonation.status,
        impersonation=impersonation,
        reachability_status=reach_status,
        reachable_paths=reachable_paths,
        source_sink_status=ss_status,
        source_sink_indicators=source_sink,
        library_status="ok",
        libraries=libraries,
    )
