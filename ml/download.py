"""Download the Drebin-215 feature-only dataset (Yerima et al., Figshare 5854653).

Stores files strictly inside gitignored data/raw/. Never downloads APKs or malware binaries.
"""

from __future__ import annotations

import hashlib
import json
import sys
import urllib.request
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = REPO_ROOT / "data" / "raw"

FIGSHARE_API_URL = "https://api.figshare.com/v2/articles/5854653"
EXPECTED_FILES = {
    "drebin-215-dataset-5560malware-9476-benign.csv",
    "dataset-features-categories.csv",
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def download_drebin() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(FIGSHARE_API_URL, headers={"User-Agent": "VigilResearch/0.2"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        meta = json.loads(resp.read().decode("utf-8"))

    license_info = meta.get("license") or {}
    print(f"Dataset title: {meta.get('title')}")
    print(f"License metadata from Figshare API: {license_info}")

    manifest: dict[str, object] = {
        "title": meta.get("title"),
        "figshare_article_id": 5854653,
        "doi": meta.get("doi"),
        "license_metadata": license_info,
        "note": (
            "Feature-only static dataset (Drebin collection, 2010-2012). No APK files downloaded."
        ),
        "files": {},
    }

    for entry in meta.get("files", []):
        name = entry.get("name")
        url = entry.get("download_url")
        if name not in EXPECTED_FILES or not url:
            continue
        dest = RAW_DIR / name
        if not dest.is_file() or dest.stat().st_size == 0:
            print(f"Downloading {name} ...")
            dreq = urllib.request.Request(url, headers={"User-Agent": "VigilResearch/0.2"})
            with urllib.request.urlopen(dreq, timeout=60) as r, dest.open("wb") as out:
                out.write(r.read())
        digest = sha256_file(dest)
        size = dest.stat().st_size
        print(f"Ready: {dest.name} ({size:,} bytes, sha256={digest[:16]}...)")
        manifest["files"][name] = {"size_bytes": size, "sha256": digest, "url": url}  # type: ignore[index]

    (RAW_DIR / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")


if __name__ == "__main__":
    try:
        download_drebin()
    except Exception as exc:
        print(f"ERROR downloading Drebin-215: {exc}", file=sys.stderr)
        print(
            "Manual download steps:\n"
            "  1. Visit https://figshare.com/articles/dataset/Android_malware_dataset_for_machine_learning_2/5854653\n"
            "  2. Download 'drebin-215-dataset-5560malware-9476-benign.csv' and 'dataset-features-categories.csv'\n"
            f"  3. Place them in {RAW_DIR}",
            file=sys.stderr,
        )
        raise SystemExit(1) from exc
