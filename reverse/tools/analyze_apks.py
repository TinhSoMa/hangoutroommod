#!/usr/bin/env python3
"""Inventory and selectively extract an APK Set for static analysis.

Manifest decoding requires androguard. Source APK/APKS files are read-only.
Existing output files are never overwritten.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import tempfile
import zipfile
from pathlib import Path, PurePosixPath
from xml.etree import ElementTree as ET


ANDROID_NS = "http://schemas.android.com/apk/res/android"
ANDROID = "{" + ANDROID_NS + "}"


def digest_stream(stream: object, algorithm: str = "sha256") -> tuple[str, int]:
    digest = hashlib.new(algorithm)
    size = 0
    while True:
        chunk = stream.read(1024 * 1024)  # type: ignore[attr-defined]
        if not chunk:
            break
        digest.update(chunk)
        size += len(chunk)
    return digest.hexdigest(), size


def write_new(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as handle:
        handle.write(data)


def split_metadata(name: str, apk: zipfile.ZipFile) -> dict[str, object]:
    infos = [item for item in apk.infolist() if not item.is_dir()]
    return {
        "name": name,
        "file_count": len(infos),
        "uncompressed_bytes": sum(item.file_size for item in infos),
        "entries": [
            {"path": item.filename, "size": item.file_size, "compressed_size": item.compress_size}
            for item in infos
        ],
    }


def decode_manifest(data: bytes) -> bytes:
    try:
        from androguard.core.axml import AXMLPrinter
        from loguru import logger
    except ImportError as exc:
        raise SystemExit("Install androguard to decode Android binary manifests") from exc
    logger.remove()
    printer = AXMLPrinter(data)
    if not printer.is_valid() or printer.get_xml() is None:
        raise ValueError("Androguard rejected AndroidManifest.xml")
    return printer.get_xml()


def manifest_summary(xml: bytes) -> dict[str, object]:
    root = ET.fromstring(xml)
    app = root.find("application")
    return {
        "package": root.get("package"),
        "version_code": root.get(ANDROID + "versionCode"),
        "version_name": root.get(ANDROID + "versionName"),
        "min_sdk": (root.find("uses-sdk").get(ANDROID + "minSdkVersion") if root.find("uses-sdk") is not None else None),
        "target_sdk": (root.find("uses-sdk").get(ANDROID + "targetSdkVersion") if root.find("uses-sdk") is not None else None),
        "permissions": [node.get(ANDROID + "name") for node in root.findall("uses-permission")],
        "application": app.attrib if app is not None else None,
        "activities": [node.attrib for node in root.findall(".//activity")],
        "services": [node.attrib for node in root.findall(".//service")],
        "receivers": [node.attrib for node in root.findall(".//receiver")],
    }


def safe_relative(name: str) -> Path:
    posix = PurePosixPath(name)
    if posix.is_absolute() or ".." in posix.parts:
        raise ValueError(f"Unsafe archive path: {name}")
    return Path(*posix.parts)


def selected_asset(name: str) -> bool:
    return (
        name in {"assets/main.js", "assets/manifest.json"}
        or (
            name.startswith("assets/src/")
            and PurePosixPath(name).suffix == ".manifest"
            and PurePosixPath(name).name.startswith(("version", "project"))
        )
        or (name.startswith("assets/assets/") and re.search(r"/config\.[^/]+\.json$", name) is not None)
    )


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    source = args.source.resolve()
    out = args.out.resolve()
    if not source.is_file() or source.suffix.lower() != ".apks":
        raise SystemExit("source must be an existing .apks file")

    out.mkdir(parents=True, exist_ok=True)
    for name in ("source.json", "file_inventory.json", "android", "extracted"):
        candidate = out / name
        if candidate.exists():
            raise SystemExit(f"Refusing to overwrite existing output: {candidate}")

    with source.open("rb") as handle:
        source_hash, source_size = digest_stream(handle)
    splits: list[dict[str, object]] = []
    manifests: dict[str, dict[str, object]] = {}
    extracted: list[dict[str, object]] = []
    certs: list[dict[str, str]] = []

    with zipfile.ZipFile(source) as bundle:
        apk_names = [item.filename for item in bundle.infolist() if item.filename.lower().endswith(".apk")]
        if not apk_names:
            raise SystemExit("No APK splits in archive")
        for apk_name in apk_names:
            with bundle.open(apk_name) as raw_split:
                split_hash, split_size = digest_stream(raw_split)
            with bundle.open(apk_name) as raw, zipfile.ZipFile(raw) as apk:
                split = split_metadata(apk_name, apk)
                split["sha256"] = split_hash
                split["compressed_size"] = split_size
                splits.append(split)
                manifest_bytes = apk.read("AndroidManifest.xml")
                manifest_xml = decode_manifest(manifest_bytes)
                split_key = Path(apk_name).stem
                write_new(out / "android" / f"{split_key}.xml", manifest_xml)
                manifests[apk_name] = manifest_summary(manifest_xml)

                for item in apk.infolist():
                    if item.is_dir() or not selected_asset(item.filename):
                        continue
                    rel = safe_relative(item.filename)
                    destination = out / "extracted" / split_key / rel
                    data = apk.read(item)
                    write_new(destination, data)
                    extracted.append({
                        "split": apk_name,
                        "path": item.filename,
                        "output": destination.relative_to(out).as_posix(),
                        "size": len(data),
                        "sha256": hashlib.sha256(data).hexdigest(),
                    })

                if split_key == "base":
                    fd, temp_name = tempfile.mkstemp(suffix=".apk")
                    os.close(fd)
                    try:
                        with bundle.open(apk_name) as src, open(temp_name, "wb") as dst:
                            while True:
                                chunk = src.read(8 * 1024 * 1024)
                                if not chunk:
                                    break
                                dst.write(chunk)
                        try:
                            from androguard.core.apk import APK
                            from loguru import logger
                            logger.remove()
                            apk_info = APK(temp_name, skip_analysis=True)
                            for cert in apk_info.get_certificates():
                                certs.append({
                                    "subject": cert.subject.human_friendly,
                                    "sha256": cert.sha256.hex(),
                                })
                        except ImportError:
                            pass
                    finally:
                        Path(temp_name).unlink(missing_ok=True)

    inventory = {
        "source": str(source),
        "source_size": source_size,
        "source_sha256": source_hash,
        "splits": splits,
        "manifests": manifests,
        "base_signing_certificates": certs,
        "extracted_files": extracted,
    }
    write_new(out / "source.json", json.dumps(inventory, ensure_ascii=False, indent=2).encode("utf-8"))
    write_new(out / "file_inventory.json", json.dumps(splits, ensure_ascii=False, indent=2).encode("utf-8"))
    print(f"source SHA-256: {source_hash}")
    print(f"splits: {len(splits)}; extracted files: {len(extracted)}")
    print(f"output: {out}")


if __name__ == "__main__":
    main()
