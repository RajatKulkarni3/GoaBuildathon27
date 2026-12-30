"""Subprocess-isolated Androguard static extractor with timeout and partial fallback."""

from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import zipfile
from pathlib import Path

from app.analysis.deep_analysers import run_deep_analysis
from app.analysis.schemas import ExtractionResult
from app.core.config import Settings

MAX_EXTRACTOR_STDOUT_BYTES = 16 * 1024 * 1024  # 16 MB stdout cap against runaway child output

WORKER_SCRIPT = r"""
import hashlib
import json
import math
import re
import sys
import time
import zipfile
from pathlib import Path

def extract_with_androguard(apk_path: Path, callgraph_budget: float = 15.0) -> dict:
    from loguru import logger
    logger.disable("androguard")

    from androguard.core.apk import APK
    from androguard.core.dex import DEX

    result = {
        "package_name": None,
        "app_name": None,
        "version_name": None,
        "version_code": None,
        "min_sdk": None,
        "target_sdk": None,
        "cert_sha256": None,
        "cert_subject": None,
        "icon_sha256": None,
        "permissions": [],
        "activities": [],
        "services": [],
        "receivers": [],
        "providers": [],
        "intent_actions": [],
        "api_calls": [],
        "commands": [],
        "domains": [],
        "urls": [],
        "classes": [],
        "has_accessibility_service": False,
        "has_notification_listener": False,
        "has_device_admin": False,
        "has_overlay_permission": False,
        "has_install_packages_permission": False,
        "partial": False,
        "extractor_used": "androguard",
        "errors": [],
        "method_api_map": {},
        "call_edges": [],
        "zip_entries": [],
    }

    apk = APK(str(apk_path))
    result["package_name"] = apk.get_package()
    try:
        result["app_name"] = apk.get_app_name()
    except Exception as exc:
        result["errors"].append(f"app_name: {exc}")
    try:
        result["version_name"] = apk.get_androidversion_name()
        result["version_code"] = str(apk.get_androidversion_code()) if apk.get_androidversion_code() is not None else None
    except Exception:
        pass
    try:
        result["min_sdk"] = int(apk.get_min_sdk_version()) if apk.get_min_sdk_version() else None
    except Exception:
        pass
    try:
        result["target_sdk"] = int(apk.get_target_sdk_version()) if apk.get_target_sdk_version() else None
    except Exception:
        pass

    perms = sorted(set(apk.get_permissions() or []))
    result["permissions"] = perms
    result["has_overlay_permission"] = "android.permission.SYSTEM_ALERT_WINDOW" in perms
    result["has_install_packages_permission"] = "android.permission.REQUEST_INSTALL_PACKAGES" in perms

    result["activities"] = sorted(set(apk.get_activities() or []))[:500]
    result["services"] = sorted(set(apk.get_services() or []))[:500]
    result["receivers"] = sorted(set(apk.get_receivers() or []))[:500]
    result["providers"] = sorted(set(apk.get_providers() or []))[:500]

    # Inspect manifest XML for special services and intent actions
    intents = set()
    try:
        xml_obj = apk.get_android_manifest_xml()
        if xml_obj is not None:
            for elem in xml_obj.iter():
                tag = elem.tag.split("}")[-1] if "}" in elem.tag else elem.tag
                name_attr = None
                perm_attr = None
                for k, v in elem.attrib.items():
                    key = k.split("}")[-1]
                    if key == "name":
                        name_attr = v
                    elif key == "permission":
                        perm_attr = v
                if tag == "action" and name_attr:
                    intents.add(name_attr)
                    if name_attr == "android.accessibilityservice.AccessibilityService":
                        result["has_accessibility_service"] = True
                    elif name_attr == "android.service.notification.NotificationListenerService":
                        result["has_notification_listener"] = True
                    elif name_attr == "android.app.action.DEVICE_ADMIN_ENABLED":
                        result["has_device_admin"] = True
                if perm_attr == "android.permission.BIND_ACCESSIBILITY_SERVICE":
                    result["has_accessibility_service"] = True
                elif perm_attr == "android.permission.BIND_NOTIFICATION_LISTENER_SERVICE":
                    result["has_notification_listener"] = True
                elif perm_attr == "android.permission.BIND_DEVICE_ADMIN":
                    result["has_device_admin"] = True
    except Exception as exc:
        result["partial"] = True
        result["errors"].append(f"manifest_xml: {exc}")
    result["intent_actions"] = sorted(intents)[:300]

    # Signing certificate fingerprint (SHA-256)
    try:
        certs = apk.get_certificates_der_v2() or apk.get_certificates_der_v3() or apk.get_certificates_der_v1()
        if certs:
            result["cert_sha256"] = hashlib.sha256(certs[0]).hexdigest()
        cert_objs = apk.get_certificates()
        if cert_objs:
            result["cert_subject"] = str(cert_objs[0].subject.human_friendly)[:200]
    except Exception as exc:
        result["errors"].append(f"certificate: {exc}")

    # App icon SHA-256 (for impersonation check)
    try:
        icon_path = apk.get_app_icon()
        if icon_path:
            icon_bytes = apk.get_file(icon_path)
            if icon_bytes:
                result["icon_sha256"] = hashlib.sha256(icon_bytes).hexdigest()
    except Exception:
        pass

    # Lightweight ZIP inspection for hidden payloads (embedded DEX/APK + entropy)
    def shannon_entropy(data: bytes) -> float:
        if not data:
            return 0.0
        counts = [0] * 256
        for b in data:
            counts[b] += 1
        n = len(data)
        return round(-sum((c / n) * math.log2(c / n) for c in counts if c), 3)

    with zipfile.ZipFile(apk_path, "r") as zf:
        for info in zf.infolist()[:3000]:
            lower = info.filename.lower()
            entry_meta = {"name": info.filename, "size": info.file_size, "magic_hex": "", "entropy": 0.0}
            if info.file_size > 0 and (
                lower.startswith("assets/") or lower.startswith("res/raw/") or
                (lower.endswith(".dex") and "/" in lower) or
                lower.endswith((".bin", ".dat", ".jar", ".apk", ".so", ".enc", ".zip"))
            ):
                try:
                    with zf.open(info.filename, "r") as entry_stream:
                        sample = entry_stream.read(65536)
                    entry_meta["magic_hex"] = sample[:8].hex()
                    entry_meta["entropy"] = shannon_entropy(sample)
                except Exception:
                    pass
            result["zip_entries"].append(entry_meta)

    # DEX bytecode scan (bounded for speed, time budget, & memory safety)
    domain_re = re.compile(rb"https?://([a-zA-Z0-9.-]+\.[a-zA-Z]{2,})")
    lib_prefixes = (
        "Landroid/support/",
        "Landroidx/",
        "Lkotlin/",
        "Lkotlinx/",
        "Lcom/google/android/gms/",
        "Lcom/google/firebase/",
        "Lcom/google/gson/",
        "Lcom/google/common/",
        "Lcom/squareup/okhttp",
        "Lokhttp3/",
        "Lretrofit2/",
        "Lcom/bumptech/glide/",
        "Lcom/facebook/",
        "Lorg/apache/",
        "Lio/reactivex/",
        "Lorg/json/",
        "Lorg/slf4j/",
        "Lcom/getcapacitor/",
        "Lorg/apache/cordova/",
    )
    command_candidates = (
        "su",
        "chmod",
        "mount",
        "remount",
        "chown",
        "pm install",
        "/system/bin",
        "/system/app",
        "getprop",
        "busybox",
    )

    api_calls = set()
    classes = set()
    commands = set()
    urls = set()
    domains = set()
    method_api_map = {}
    deadline = time.monotonic() + max(float(callgraph_budget), 1.0)
    budget_hit = False

    dex_names = [n for n in apk.get_files() if n.endswith(".dex") and "/" not in n][:8]
    for dex_name in dex_names:
        if time.monotonic() >= deadline:
            budget_hit = True
            break
        try:
            raw_dex = apk.get_file(dex_name)
            if not raw_dex:
                continue
            d = DEX(raw_dex)
            dex_classes = list(d.get_classes())
            # Inspect app-owned classes first so large SDKs don't starve method_api_map
            dex_classes.sort(
                key=lambda c: 1 if any(c.get_name().startswith(p) for p in lib_prefixes) else 0
            )
            for cls in dex_classes:
                if time.monotonic() >= deadline:
                    budget_hit = True
                    break
                cname = cls.get_name()
                if len(classes) < 2500:
                    classes.add(cname)
                for m in cls.get_methods():
                    code = m.get_code()
                    if code is None:
                        continue
                    called = []
                    for ins in code.get_bc().get_instructions():
                        out = ins.get_output()
                        if "L" in out and "->" in out:
                            token = out.split(",")[-1].strip()
                            if token.startswith("L") and "->" in token:
                                sig = token.split("(")[0]
                                if len(api_calls) < 12000:
                                    api_calls.add(sig)
                                if len(called) < 40:
                                    called.append(sig)
                        elif "L" in out and ";" in out:
                            # Capture class references (const-class / new-instance / check-cast)
                            for part in out.split(","):
                                p = part.strip()
                                if p.startswith("L") and p.endswith(";") and "/" in p and len(api_calls) < 12000:
                                    api_calls.add(p)
                    if called and len(method_api_map) < 1500:
                        method_api_map[f"{cname}->{m.get_name()}"] = sorted(set(called))

            # Scan printable strings in DEX for URLs/commands
            for s in d.get_strings():
                if not s or len(s) > 400:
                    continue
                if s.startswith("http://") or s.startswith("https://"):
                    if len(urls) < 150:
                        urls.add(s[:200])
                    m_dom = domain_re.match(s.encode("utf-8", "ignore"))
                    if m_dom and len(domains) < 150:
                        domains.add(m_dom.group(1).decode("ascii", "ignore").lower())
                low_s = s.lower()
                for cmd in command_candidates:
                    if cmd.startswith("/system/"):
                        if cmd in low_s:
                            commands.add(cmd)
                    elif low_s == cmd or low_s.startswith(cmd + " "):
                        commands.add(cmd)
        except Exception as exc:
            result["partial"] = True
            result["errors"].append(f"dex({dex_name}): {exc}")

    if budget_hit:
        result["partial"] = True
        result["errors"].append(
            f"DEX/call-graph scan hit {callgraph_budget:.0f}s time budget; partial results returned."
        )

    # Prioritize Android/Java/Dalvik/Apache/crypto APIs before capping so alphabetical truncation never drops ML features
    priority_prefixes = ("Landroid/", "Ljava/", "Ljavax/", "Ldalvik/", "Lorg/apache/")
    sorted_apis = sorted(api_calls)
    prioritized = [a for a in sorted_apis if a.startswith(priority_prefixes)]
    others = [a for a in sorted_apis if not a.startswith(priority_prefixes)]
    result["api_calls"] = (prioritized + others)[:6000]

    result["classes"] = sorted(classes)[:2500]
    result["commands"] = sorted(commands)
    result["urls"] = sorted(urls)[:100]
    result["domains"] = sorted(domains)[:100]
    result["method_api_map"] = method_api_map
    return result

if __name__ == "__main__":
    apk_path = Path(sys.argv[1])
    budget = float(sys.argv[2]) if len(sys.argv) > 2 else 15.0
    out = extract_with_androguard(apk_path, budget)
    print(json.dumps(out))
"""


def _minimal_zip_fallback(
    apk_path: Path, error_note: str, registry_path: Path | None = None
) -> ExtractionResult:
    """Fallback partial extractor when Androguard fails or times out."""
    zip_entries: list[dict[str, object]] = []
    errors = [error_note]
    try:
        with zipfile.ZipFile(apk_path, "r") as zf:
            for info in zf.infolist()[:2000]:
                zip_entries.append(
                    {"name": info.filename, "size": info.file_size, "magic_hex": "", "entropy": 0.0}
                )
    except Exception as exc:
        errors.append(f"zip_fallback: {exc}")

    extraction = ExtractionResult(
        partial=True,
        extractor_used="zip_fallback",
        errors=errors,
    )
    extraction.deep = run_deep_analysis(
        extraction, zip_entries=zip_entries, method_api_map={}, registry_path=registry_path
    )
    return extraction


def extract_apk(apk_path: Path, settings: Settings) -> ExtractionResult:
    """Run Androguard extraction inside an isolated child process group with hard timeout & output cap."""
    proc: subprocess.Popen[bytes] | None = None
    try:
        proc = subprocess.Popen(
            [
                sys.executable,
                "-c",
                WORKER_SCRIPT,
                str(apk_path),
                str(settings.callgraph_timeout_seconds),
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            start_new_session=True,
        )
        stdout_bytes, stderr_bytes = proc.communicate(timeout=settings.analyser_timeout_seconds)
    except subprocess.TimeoutExpired:
        if proc is not None:
            try:
                os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
            except (OSError, ProcessLookupError):
                proc.kill()
            proc.communicate()
        return _minimal_zip_fallback(
            apk_path,
            f"Extraction timed out after {settings.analyser_timeout_seconds}s; partial result returned.",
            registry_path=settings.registry_path,
        )
    except OSError as exc:
        return _minimal_zip_fallback(
            apk_path,
            f"Extractor subprocess failed to start: {exc}",
            registry_path=settings.registry_path,
        )

    if len(stdout_bytes) > MAX_EXTRACTOR_STDOUT_BYTES:
        return _minimal_zip_fallback(
            apk_path,
            "Extractor output exceeded safety limit; partial result returned.",
        )

    stdout_text = stdout_bytes.decode("utf-8", errors="replace")
    stderr_text = stderr_bytes.decode("utf-8", errors="replace")

    if proc.returncode != 0 or not stdout_text.strip():
        stderr_snippet = stderr_text.strip().splitlines()
        msg = stderr_snippet[-1][:240] if stderr_snippet else f"exit code {proc.returncode}"
        return _minimal_zip_fallback(
            apk_path,
            f"Androguard could not finish parsing ({msg}).",
            registry_path=settings.registry_path,
        )

    try:
        raw = json.loads(stdout_text.strip().splitlines()[-1])
    except json.JSONDecodeError as exc:
        return _minimal_zip_fallback(
            apk_path,
            f"Extractor output could not be decoded: {exc}",
            registry_path=settings.registry_path,
        )

    zip_entries = raw.pop("zip_entries", [])
    method_api_map = raw.pop("method_api_map", {})
    raw.pop("call_edges", None)

    extraction = ExtractionResult.model_validate(raw)
    extraction.deep = run_deep_analysis(
        extraction,
        zip_entries=zip_entries,
        method_api_map=method_api_map,
        registry_path=settings.registry_path,
    )
    return extraction
