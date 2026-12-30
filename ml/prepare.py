"""Build ml/feature_map.yaml (feature parity gate), deduplicate Drebin-215, and save stratified splits."""

from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import yaml
from sklearn.model_selection import train_test_split

REPO_ROOT = Path(__file__).resolve().parents[1]
RAW_CSV = REPO_ROOT / "data" / "raw" / "drebin-215-dataset-5560malware-9476-benign.csv"
CAT_CSV = REPO_ROOT / "data" / "raw" / "dataset-features-categories.csv"
PROCESSED_DIR = REPO_ROOT / "data" / "processed"
FEATURE_MAP_PATH = REPO_ROOT / "ml" / "feature_map.yaml"

SEED = 42

# Columns in Drebin-215 that are ambiguous, mis-categorized, or too generic to reproduce reliably via Androguard.
DROPPED_COLUMNS: dict[str, str] = {
    "Binder": "Too generic token; matches unrelated helper names and comments.",
    "IBinder": "Too generic token; duplicates android.os.IBinder with false substring hits.",
    "SET_ALARM": "Listed under API calls in Drebin CSV; actually an intent/permission token without exact signature.",
    "ACCOUNT_MANAGER": "Listed under API calls in Drebin CSV; actually a permission string.",
    "android.intent.action.SEND": "Listed under API calls in Drebin CSV instead of Intent category.",
    "IRemoteService": "Generic interface name; unreliable substring match across apps.",
    "MessengerService": "Generic service name; unreliable substring match across apps.",
    "createSubprocess": "Deprecated internal method rarely exposed in modern Dalvik bytecode signatures.",
    "intent.action.RUN": "Missing standard 'android.' namespace prefix; ambiguous match.",
    "KeySpec": "Too generic substring; covered more specifically by SecretKeySpec.",
    "SecretKey": "Too generic substring; matches helper classes and unrelated variables.",
    "ClassLoader": "Too generic substring; covered specifically by DexClassLoader/PathClassLoader/URLClassLoader.",
}

# Exact Dalvik/Androguard signature mappings for API call columns.
API_PATTERNS: dict[str, str] = {
    "transact": "->transact",
    "onServiceConnected": "->onServiceConnected",
    "bindService": "->bindService",
    "attachInterface": "->attachInterface",
    "ServiceConnection": "Landroid/content/ServiceConnection;",
    "android.os.Binder": "Landroid/os/Binder;",
    "Ljava.lang.Class.getCanonicalName": "Ljava/lang/Class;->getCanonicalName",
    "Ljava.lang.Class.getMethods": "Ljava/lang/Class;->getMethods",
    "Ljava.lang.Class.cast": "Ljava/lang/Class;->cast",
    "Ljava.net.URLDecoder": "Ljava/net/URLDecoder;",
    "android.content.pm.Signature": "Landroid/content/pm/Signature;",
    "android.telephony.SmsManager": "Landroid/telephony/SmsManager;",
    "getBinder": "->getBinder",
    "android.content.Context.registerReceiver": "->registerReceiver",
    "Landroid.content.Context.registerReceiver": "Landroid/content/Context;->registerReceiver",
    "Ljava.lang.Class.getField": "Ljava/lang/Class;->getField",
    "Landroid.content.Context.unregisterReceiver": "->unregisterReceiver",
    "Ljava.lang.Class.getDeclaredField": "Ljava/lang/Class;->getDeclaredField",
    "getCallingUid": "->getCallingUid",
    "Ljavax.crypto.spec.SecretKeySpec": "Ljavax/crypto/spec/SecretKeySpec;",
    "android.content.pm.PackageInfo": "Landroid/content/pm/PackageInfo;",
    "TelephonyManager.getLine1Number": "Landroid/telephony/TelephonyManager;->getLine1Number",
    "DexClassLoader": "Ldalvik/system/DexClassLoader;",
    "HttpGet.init": "Lorg/apache/http/client/methods/HttpGet;-><init>",
    "Ljava.lang.Class.getMethod": "Ljava/lang/Class;->getMethod",
    "System.loadLibrary": "Ljava/lang/System;->loadLibrary",
    "Ljavax.crypto.Cipher": "Ljavax/crypto/Cipher;",
    "android.telephony.gsm.SmsManager": "Landroid/telephony/gsm/SmsManager;",
    "TelephonyManager.getSubscriberId": "Landroid/telephony/TelephonyManager;->getSubscriberId",
    "Runtime.getRuntime": "Ljava/lang/Runtime;->getRuntime",
    "Ljava.lang.Object.getClass": "Ljava/lang/Object;->getClass",
    "Ljava.lang.Class.forName": "Ljava/lang/Class;->forName",
    "android.os.IBinder": "Landroid/os/IBinder;",
    "URLClassLoader": "Ljava/net/URLClassLoader;",
    "abortBroadcast": "->abortBroadcast",
    "TelephonyManager.getDeviceId": "Landroid/telephony/TelephonyManager;->getDeviceId",
    "getCallingPid": "->getCallingPid",
    "Ljava.lang.Class.getPackage": "Ljava/lang/Class;->getPackage",
    "Ljava.lang.Class.getDeclaredClasses": "Ljava/lang/Class;->getDeclaredClasses",
    "PathClassLoader": "Ldalvik/system/PathClassLoader;",
    "TelephonyManager.getSimSerialNumber": "Landroid/telephony/TelephonyManager;->getSimSerialNumber",
    "Runtime.load": "Ljava/lang/Runtime;->load",
    "TelephonyManager.getCallState": "Landroid/telephony/TelephonyManager;->getCallState",
    "TelephonyManager.getSimCountryIso": "Landroid/telephony/TelephonyManager;->getSimCountryIso",
    "sendMultipartTextMessage": "->sendMultipartTextMessage",
    "PackageInstaller": "Landroid/content/pm/PackageInstaller;",
    "sendDataMessage": "->sendDataMessage",
    "HttpPost.init": "Lorg/apache/http/client/methods/HttpPost;-><init>",
    "Ljava.lang.Class.getClasses": "Ljava/lang/Class;->getClasses",
    "TelephonyManager.isNetworkRoaming": "Landroid/telephony/TelephonyManager;->isNetworkRoaming",
    "HttpUriRequest": "Lorg/apache/http/client/methods/HttpUriRequest;",
    "divideMessage": "->divideMessage",
    "Runtime.exec": "Ljava/lang/Runtime;->exec",
    "TelephonyManager.getNetworkOperator": "Landroid/telephony/TelephonyManager;->getNetworkOperator",
    "TelephonyManager.getSimOperator": "Landroid/telephony/TelephonyManager;->getSimOperator",
    "onBind": "->onBind",
    "Process.start": "Ljava/lang/Process;->start",
    "Context.bindService": "->bindService",
    "ProcessBuilder": "Ljava/lang/ProcessBuilder;",
    "Ljava.lang.Class.getResource": "Ljava/lang/Class;->getResource",
    "defineClass": "->defineClass",
    "findClass": "->findClass",
    "Runtime.loadLibrary": "Ljava/lang/Runtime;->loadLibrary",
}


def build_feature_map(raw_categories: list[tuple[str, str]]) -> dict[str, Any]:
    columns: list[dict[str, Any]] = []
    dropped: list[dict[str, str]] = []

    for col_name, cat in raw_categories:
        if col_name == "class":
            continue
        if col_name in DROPPED_COLUMNS:
            dropped.append({"name": col_name, "category": cat, "reason": DROPPED_COLUMNS[col_name]})
            continue
        if cat == "Manifest Permission":
            columns.append(
                {
                    "name": col_name,
                    "type": "permission",
                    "pattern": f"android.permission.{col_name}",
                    "label": col_name.replace("_", " ").title(),
                }
            )
        elif cat == "Intent":
            columns.append(
                {
                    "name": col_name,
                    "type": "intent",
                    "pattern": col_name,
                    "label": col_name.rsplit(".", 1)[-1].replace("_", " ").title(),
                }
            )
        elif cat == "API call signature":
            if col_name not in API_PATTERNS:
                dropped.append(
                    {
                        "name": col_name,
                        "category": cat,
                        "reason": "No verified Androguard Dalvik mapping.",
                    }
                )
                continue
            columns.append(
                {
                    "name": col_name,
                    "type": "api",
                    "pattern": API_PATTERNS[col_name],
                    "label": col_name,
                }
            )
        elif cat == "Commands signature":
            columns.append(
                {
                    "name": col_name,
                    "type": "command",
                    "pattern": col_name.lower(),
                    "label": f"Shell command: {col_name}",
                }
            )
        else:
            dropped.append(
                {"name": col_name, "category": cat, "reason": f"Unknown category: {cat}"}
            )

    total = len(columns) + len(dropped)
    dropped_pct = round(100.0 * len(dropped) / max(total, 1), 2)
    return {
        "version": 1,
        "dataset": "Drebin-215 (Yerima et al., Figshare 5854653, 2010-2012)",
        "total_source_columns": total,
        "kept_count": len(columns),
        "dropped_count": len(dropped),
        "dropped_percent": dropped_pct,
        "columns": columns,
        "dropped": dropped,
    }


def main() -> None:
    if not RAW_CSV.is_file() or not CAT_CSV.is_file():
        raise SystemExit("Raw Drebin files missing. Run `uv run python ml/download.py` first.")

    with CAT_CSV.open("r", encoding="utf-8-sig") as f:
        raw_categories = [(r[0].strip(), r[1].strip()) for r in csv.reader(f) if len(r) >= 2]

    fmap = build_feature_map(raw_categories)
    FEATURE_MAP_PATH.write_text(yaml.safe_dump(fmap, sort_keys=False), encoding="utf-8")
    print(
        f"Feature parity gate: kept {fmap['kept_count']}/{fmap['total_source_columns']} "
        f"(dropped {fmap['dropped_count']} = {fmap['dropped_percent']}%)"
    )
    if fmap["dropped_percent"] > 15.0:
        raise SystemExit(
            f"STOP: Dropped {fmap['dropped_percent']}% of columns (>15% gate threshold)."
        )

    raw_bytes = RAW_CSV.read_bytes()
    data_sha256 = hashlib.sha256(raw_bytes).hexdigest()

    df = pd.read_csv(RAW_CSV, low_memory=False)
    # Replace '?' non-numeric placeholders with 0 honestly and report count
    feature_cols = [c["name"] for c in fmap["columns"]]
    df_features = df[feature_cols].replace("?", np.nan)
    non_numeric_count = int(df_features.isna().sum().sum())
    df_features = df_features.apply(pd.to_numeric, errors="coerce").fillna(0).astype(np.int8)
    labels = df["class"].astype(str).str.strip().map({"B": 0, "S": 1})
    valid_mask = labels.notna()
    df_features = df_features.loc[valid_mask].reset_index(drop=True)
    y = labels.loc[valid_mask].astype(np.int8).reset_index(drop=True)

    rows_initial = len(df_features)

    # Remove conflicting-label rows BEFORE splitting
    combined = df_features.copy()
    combined["_y"] = y
    label_nunique = combined.groupby(feature_cols, sort=False)["_y"].transform("nunique")
    conflicting_rows = int((label_nunique > 1).sum())
    combined = combined.loc[label_nunique == 1].reset_index(drop=True)

    # Remove exact duplicate feature rows BEFORE splitting
    rows_before_dedup = len(combined)
    combined = combined.drop_duplicates(subset=feature_cols, keep="first").reset_index(drop=True)
    duplicate_rows_removed = rows_before_dedup - len(combined)

    X = combined[feature_cols].to_numpy(dtype=np.float32)
    y_clean = combined["_y"].to_numpy(dtype=np.int8)

    # Stratified split: 64% train, 16% val, 20% test (fixed seed)
    X_trainval, X_test, y_trainval, y_test = train_test_split(
        X, y_clean, test_size=0.20, stratify=y_clean, random_state=SEED
    )
    X_train, X_val, y_train, y_val = train_test_split(
        X_trainval, y_trainval, test_size=0.20, stratify=y_trainval, random_state=SEED
    )

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        PROCESSED_DIR / "splits.npz",
        X_train=X_train,
        y_train=y_train,
        X_val=X_val,
        y_val=y_val,
        X_test=X_test,
        y_test=y_test,
        feature_names=np.array(feature_cols, dtype=object),
    )

    prep_stats = {
        "seed": SEED,
        "raw_sha256": data_sha256,
        "rows_initial": rows_initial,
        "non_numeric_cells_replaced_with_0": non_numeric_count,
        "conflicting_label_rows_removed": conflicting_rows,
        "exact_duplicate_rows_removed": duplicate_rows_removed,
        "rows_clean": int(len(y_clean)),
        "benign_clean": int((y_clean == 0).sum()),
        "malware_clean": int((y_clean == 1).sum()),
        "train_rows": int(len(y_train)),
        "val_rows": int(len(y_val)),
        "test_rows": int(len(y_test)),
        "kept_features": fmap["kept_count"],
        "dropped_features": fmap["dropped_count"],
        "dropped_percent": fmap["dropped_percent"],
    }
    (PROCESSED_DIR / "prep_stats.json").write_text(
        json.dumps(prep_stats, indent=2), encoding="utf-8"
    )
    print(json.dumps(prep_stats, indent=2))


if __name__ == "__main__":
    main()
