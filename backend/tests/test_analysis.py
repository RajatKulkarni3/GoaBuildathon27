"""Unit tests for rules, scoring guards, deep analysers, claim check, explainer, and feature parity."""

from __future__ import annotations

import json
from pathlib import Path

from app.analysis.claims import check_promise_vs_capabilities
from app.analysis.deep_analysers import run_deep_analysis
from app.analysis.explainer import build_safe_llm_payload, explain_result
from app.analysis.model_runner import vectorize_extraction
from app.analysis.rules import evaluate_rules, get_catalogue_entry_map
from app.analysis.sandbox import check_sandbox_isolation, detect_bait_otp_leak, generate_bait_otp
from app.analysis.schemas import ExtractionResult, ModelOutput
from app.analysis.scorer import compute_score
from app.core.config import Settings

REPO_ROOT = Path(__file__).resolve().parents[2]
RULES_PATH = REPO_ROOT / "rules" / "catalogue.yaml"
REGISTRY_PATH = REPO_ROOT / "rules" / "impersonation_registry.yaml"


def _settings() -> Settings:
    return Settings(
        rules_path=RULES_PATH,
        registry_path=REGISTRY_PATH,
        gemini_api_key="",
        gemini_model="",
    )


def test_critical_sms_network_combo_forces_high_risk() -> None:
    ext = ExtractionResult(
        permissions=["android.permission.READ_SMS", "android.permission.INTERNET"],
    )
    findings, rule_score = evaluate_rules(ext, RULES_PATH)
    combo_ids = {f.id for f in findings if f.is_combination}
    assert "COMBO_SMS_NETWORK" in combo_ids

    claim = check_promise_vs_capabilities(findings, claimed_type="wedding_invite")
    assert len(claim.contradictions) >= 1
    assert claim.score_adjustment > 0

    score = compute_score(
        findings, rule_score, ModelOutput(available=False), claim, ext, _settings()
    )
    assert score.band == "High risk"
    assert score.forced_by_combination is not None


def test_critical_accessibility_overlay_combo() -> None:
    ext = ExtractionResult(
        permissions=[
            "android.permission.BIND_ACCESSIBILITY_SERVICE",
            "android.permission.SYSTEM_ALERT_WINDOW",
        ],
        has_accessibility_service=True,
        has_overlay_permission=True,
    )
    findings, rule_score = evaluate_rules(ext, RULES_PATH)
    assert any(f.id == "COMBO_ACCESSIBILITY_OVERLAY" for f in findings)
    score = compute_score(
        findings,
        rule_score,
        ModelOutput(available=False),
        check_promise_vs_capabilities(findings, "other"),
        ext,
        _settings(),
    )
    assert score.band == "High risk"


def test_lowest_band_still_warns_never_calls_safe() -> None:
    ext = ExtractionResult()
    findings, rule_score = evaluate_rules(ext, RULES_PATH)
    claim = check_promise_vs_capabilities(findings, "other")
    score = compute_score(
        findings, rule_score, ModelOutput(available=False), claim, ext, _settings()
    )
    assert score.band == "No major indicators found"

    exp = explain_result(score, findings, claim, "clean.apk", _settings())
    assert "safe" not in exp.headline.lower()
    assert "official app store" in exp.official_store_reminder.lower()
    assert "whatsapp" in exp.official_store_reminder.lower()


def test_incomplete_parse_and_hidden_code_prevent_lowest_band() -> None:
    ext_partial = ExtractionResult(partial=True)
    score_p = compute_score(
        [],
        0.0,
        ModelOutput(available=False),
        check_promise_vs_capabilities([]),
        ext_partial,
        _settings(),
    )
    assert score_p.band == "Needs review"
    assert score_p.incomplete_parse_guard is True

    ext_hidden = ExtractionResult()
    ext_hidden.deep = run_deep_analysis(
        ext_hidden,
        zip_entries=[
            {
                "name": "assets/hidden.dat",
                "size": 4096,
                "magic_hex": "6465780a30333500",
                "entropy": 6.5,
            }
        ],
        method_api_map={},
        registry_path=REGISTRY_PATH,
    )
    assert ext_hidden.deep.has_hidden_code_signals is True
    score_h = compute_score(
        [],
        0.0,
        ModelOutput(available=False),
        check_promise_vs_capabilities([]),
        ext_hidden,
        _settings(),
    )
    assert score_h.band == "Needs review"
    assert score_h.hidden_code_guard is True


def test_deep_analysers_impersonation_reachability_source_sink_libraries() -> None:
    ext = ExtractionResult(
        app_name="YONO SBI Update",
        package_name="com.scam.fakeupdate",
        cert_sha256="deadbeef",
        classes=[
            "Landroidx/core/app/ActivityCompat;",
            "Lcom/google/gson/Gson;",
            "Lcom/scam/SmsReceiver;",
        ],
        receivers=["com.scam.SmsReceiver"],
        api_calls=[
            "Landroid/telephony/SmsMessage;->getMessageBody",
            "Landroid/telephony/SmsManager;->sendTextMessage",
            "Ljava/net/HttpURLConnection;->openConnection",
        ],
    )
    deep = run_deep_analysis(
        ext,
        zip_entries=[],
        method_api_map={
            "Lcom/scam/SmsReceiver;->onReceive": [
                "Landroid/telephony/SmsMessage;->getMessageBody",
                "Landroid/telephony/SmsManager;->sendTextMessage",
            ]
        },
        registry_path=REGISTRY_PATH,
    )
    assert deep.impersonation.cert_mismatch is True
    assert deep.libraries.library_classes == 2
    assert deep.libraries.app_classes == 1
    assert len(deep.reachable_paths) == 1
    assert len(deep.source_sink_indicators) == 1


def test_llm_explainer_never_sends_raw_apk_strings_and_rejects_safe() -> None:
    ext = ExtractionResult(
        app_name="SECRET_APK_TITLE_XYZ",
        package_name="com.untrusted.rawpkg",
        domains=["evil-raw-domain.invalid"],
        permissions=["android.permission.READ_SMS"],
    )
    findings, rule_score = evaluate_rules(ext, RULES_PATH)
    claim = check_promise_vs_capabilities(findings, "wedding_invite", "MY_PRIVATE_PASTE_TOKEN_999")
    score = compute_score(
        findings, rule_score, ModelOutput(available=False), claim, ext, _settings()
    )
    cat_map = get_catalogue_entry_map(RULES_PATH)

    payload = build_safe_llm_payload(score, findings, cat_map)
    blob = json.dumps(payload)
    assert "SECRET_APK_TITLE_XYZ" not in blob
    assert "com.untrusted.rawpkg" not in blob
    assert "evil-raw-domain.invalid" not in blob
    assert "MY_PRIVATE_PASTE_TOKEN_999" not in blob
    assert "PERM_READ_SMS" in blob

    class FakeLLM:
        def __init__(self, reply: str) -> None:
            self.reply = reply
            self.last_prompt = ""

        def generate(self, prompt: str) -> str:
            self.last_prompt = prompt
            return self.reply

    good_llm = FakeLLM(
        "This file can read your text messages including bank codes. Do not install apps sent in chat."
    )
    exp_ok = explain_result(
        score, findings, claim, "x.apk", _settings(), cat_map, llm_client=good_llm
    )
    assert exp_ok.provider == "gemini"
    assert "SECRET_APK_TITLE_XYZ" not in good_llm.last_prompt

    unsafe_llm = FakeLLM("This app is completely safe to install!")
    exp_fb = explain_result(
        score, findings, claim, "x.apk", _settings(), cat_map, llm_client=unsafe_llm
    )
    assert exp_fb.provider == "gemini_fallback_template"
    assert "safe" not in exp_fb.summary.lower()

    sneaky_llm = FakeLLM("Overall this app appears safe and harmless.")
    exp_sneaky = explain_result(
        score, findings, claim, "x.apk", _settings(), cat_map, llm_client=sneaky_llm
    )
    assert exp_sneaky.provider == "gemini_fallback_template"

    downplay_llm = FakeLLM("It looks low risk overall.")
    exp_downplay = explain_result(
        score, findings, claim, "x.apk", _settings(), cat_map, llm_client=downplay_llm
    )
    assert exp_downplay.provider == "gemini_fallback_template"


def test_transitive_reachability_and_word_boundary_claims() -> None:
    ext = ExtractionResult(
        app_name="YONO SBI Helper",
        package_name="com.unrelated.helper",
        cert_sha256="deadbeef",
        receivers=["com.scam.SmsReceiver"],
    )
    deep = run_deep_analysis(
        ext,
        zip_entries=[],
        method_api_map={
            "Lcom/scam/SmsReceiver;->onReceive": ["Lcom/scam/Helper;->forward"],
            "Lcom/scam/Helper;->forward": ["Landroid/telephony/SmsManager;->sendTextMessage"],
        },
        registry_path=REGISTRY_PATH,
    )
    assert len(deep.reachable_paths) == 1
    assert len(deep.reachable_paths[0].path) == 3
    assert deep.impersonation.cert_mismatch is True
    assert "not yet recorded" in deep.impersonation.note.lower()

    # Substring false-positive words like "postponed", "powerful", or "defined" must not trigger claim hints
    claim_clean = check_promise_vs_capabilities(
        [],
        claimed_type="not_sure",
        pasted_message="The meeting was postponed; a powerful team defined the plan for a billion users.",
    )
    assert claim_clean.message_hint_detected is None


def test_feature_map_yaml_vectorization_and_parity() -> None:
    import yaml

    fmap_path = REPO_ROOT / "ml" / "feature_map.yaml"
    fmap = yaml.safe_load(fmap_path.read_text(encoding="utf-8"))
    cols = fmap["columns"]
    dropped = fmap["dropped"]
    assert fmap["kept_count"] == len(cols)
    assert fmap["dropped_count"] == len(dropped)
    assert fmap["kept_count"] + fmap["dropped_count"] == fmap["total_source_columns"]

    feature_names = [c["name"] for c in cols]
    feature_rules = {c["name"]: c for c in cols}
    assert feature_rules["Process.start"]["pattern"] == "Ljava/lang/Process;->start"
    assert (
        feature_rules["Landroid.content.Context.registerReceiver"]["pattern"]
        == "Landroid/content/Context;->registerReceiver"
    )

    # Thread;->start must NOT trigger Process.start
    ext_thread_only = ExtractionResult(
        permissions=["android.permission.READ_SMS"],
        intent_actions=["android.intent.action.BOOT_COMPLETED"],
        api_calls=["Ljava/lang/Thread;->start"],
        commands=["chmod"],
    )
    vec = vectorize_extraction(ext_thread_only, feature_names, feature_rules)
    assert int(vec[feature_names.index("Process.start")]) == 0
    assert int(vec[feature_names.index("READ_SMS")]) == 1
    assert int(vec[feature_names.index("android.intent.action.BOOT_COMPLETED")]) == 1
    assert int(vec[feature_names.index("chmod")]) == 1

    ext_process = ExtractionResult(api_calls=["Ljava/lang/Process;->start"])
    vec_p = vectorize_extraction(ext_process, feature_names, feature_rules)
    assert int(vec_p[feature_names.index("Process.start")]) == 1


def test_impersonation_registry_policy_and_verified_cert_fixture(tmp_path: Path) -> None:
    import yaml

    real_reg = yaml.safe_load(REGISTRY_PATH.read_text(encoding="utf-8"))
    assert len(real_reg["apps"]) == 7
    assert real_reg["validation_policy"]["match_mode"] == "word_boundary"
    for entry in real_reg["apps"]:
        assert entry["source_url"].startswith("https://")
        assert entry["package_name"]
        # Non-negotiable rule: never invent certificate hashes
        assert entry["cert_sha256"] is None

    # Matching official package with unverified cert reports partial status (never falsely verified)
    ext_official = ExtractionResult(
        app_name="UMANG",
        package_name="in.gov.umang.negd.g2c",
        cert_sha256="aaaa1111",
    )
    deep_off = run_deep_analysis(ext_official, registry_path=REGISTRY_PATH)
    assert deep_off.impersonation.status == "partial"
    assert deep_off.impersonation.cert_verified_in_registry is False
    assert deep_off.impersonation.cert_mismatch is False

    # Word-boundary prevents substring false positive ("chumang" does not contain word "umang")
    ext_unrelated = ExtractionResult(
        app_name="Chumang Notes",
        package_name="com.example.chumang",
    )
    deep_unrel = run_deep_analysis(ext_unrelated, registry_path=REGISTRY_PATH)
    assert deep_unrel.impersonation.matched_brand is None

    # Synthetic test-only registry fixture proves verified cert match & mismatch paths
    synth_reg = tmp_path / "synth_registry.yaml"
    synth_reg.write_text(
        yaml.safe_dump(
            {
                "version": 1,
                "validation_policy": {
                    "match_mode": "word_boundary",
                    "flag_lookalike_package_mismatch": True,
                    "when_cert_unverified": "partial",
                },
                "apps": [
                    {
                        "brand": "Example Test Bank",
                        "package_name": "com.example.bank",
                        "name_aliases": ["example test bank"],
                        "cert_sha256": "00112233445566778899aabbccddeeff00112233445566778899aabbccddeeff",
                        "icon_sha256": None,
                        "source_url": "https://example.invalid/test-fixture",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    mismatch = run_deep_analysis(
        ExtractionResult(
            app_name="Example Test Bank",
            package_name="com.example.bank",
            cert_sha256="ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff",
        ),
        registry_path=synth_reg,
    )
    assert mismatch.impersonation.cert_mismatch is True
    assert mismatch.impersonation.cert_verified_in_registry is True

    match = run_deep_analysis(
        ExtractionResult(
            app_name="Example Test Bank",
            package_name="com.example.bank",
            cert_sha256="00112233445566778899aabbccddeeff00112233445566778899aabbccddeeff",
        ),
        registry_path=synth_reg,
    )
    assert match.impersonation.cert_mismatch is False
    assert match.impersonation.cert_verified_in_registry is True


def test_matching_claim_never_lowers_score() -> None:
    ext = ExtractionResult(permissions=["android.permission.READ_SMS"])
    findings, rule_score = evaluate_rules(ext, RULES_PATH)
    claim = check_promise_vs_capabilities(findings, claimed_type="other")
    assert claim.score_adjustment >= 0.0
    score = compute_score(
        findings, rule_score, ModelOutput(available=False), claim, ext, _settings()
    )
    assert score.total_score >= rule_score


def test_feature_vectorization_covers_all_four_types() -> None:
    ext = ExtractionResult(
        permissions=["android.permission.READ_SMS"],
        intent_actions=["android.intent.action.BOOT_COMPLETED"],
        api_calls=["Ldalvik/system/DexClassLoader;->loadClass"],
        commands=["chmod"],
    )
    names = ["READ_SMS", "BOOT_COMPLETED", "DexClassLoader", "chmod", "SEND_SMS"]
    rules = {
        "READ_SMS": {"type": "permission", "pattern": "android.permission.READ_SMS"},
        "BOOT_COMPLETED": {"type": "intent", "pattern": "android.intent.action.BOOT_COMPLETED"},
        "DexClassLoader": {"type": "api", "pattern": "Ldalvik/system/DexClassLoader;"},
        "chmod": {"type": "command", "pattern": "chmod"},
        "SEND_SMS": {"type": "permission", "pattern": "android.permission.SEND_SMS"},
    }
    vec = vectorize_extraction(ext, names, rules)
    assert [int(x) for x in vec] == [1, 1, 1, 1, 0]


def test_sandbox_isolation_and_bait_otp_states() -> None:
    iso = check_sandbox_isolation(sandbox_enabled=False)
    assert iso.passed is False
    assert len(iso.reasons) >= 1

    iso_ok = check_sandbox_isolation(
        sandbox_enabled=True,
        emulator_available=True,
        snapshot_clean=True,
        internet_blocked=True,
        lan_blocked=True,
        fake_server_ready=True,
    )
    assert iso_ok.passed is True

    otp = generate_bait_otp()
    assert len(otp) == 6 and otp.isdigit()
    assert detect_bait_otp_leak(otp, [], [], sandbox_ran=False).status == "did_not_run"
    assert (
        detect_bait_otp_leak(otp, ["hello"], ["{}"], sandbox_ran=True).status == "nothing_observed"
    )
    hit = detect_bait_otp_leak(otp, [f"Your code is {otp}"], [], sandbox_ran=True)
    assert hit.status == "observed_match"
    assert len(hit.evidence) == 1
