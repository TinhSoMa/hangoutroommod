#!/usr/bin/env python3
"""Decrypt the Cocos JSC scripts in Haunted Room 1.10000.48.

The input is read-only. Decoded JavaScript is written under the version's
decrypted/ directory, preserving paths and replacing .jsc with .js.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import struct
from datetime import datetime
from pathlib import Path


KEY = b"9f6367d4-29d4-45"
DELTA = 0x9E3779B9
MASK32 = 0xFFFFFFFF
SCRIPT_PATH = Path(__file__).resolve()
REVERSE_DIR = SCRIPT_PATH.parents[1]
VERSION_DIR = REVERSE_DIR / "1.10000.48"
DEFAULT_SOURCE = VERSION_DIR / "build" / "base-universal-decoded" / "assets"
DEFAULT_OUTPUT = VERSION_DIR / "decrypted"


def decrypt_xxtea(ciphertext: bytes, key: bytes = KEY) -> bytes:
    if len(ciphertext) % 4:
        raise ValueError("ciphertext length is not divisible by four")

    words = list(struct.unpack(f"<{len(ciphertext) // 4}I", ciphertext))
    if len(words) < 2:
        raise ValueError("ciphertext is too short")

    key_words = list(struct.unpack("<4I", (key + b"\0" * 16)[:16]))
    n = len(words) - 1
    y = words[0]
    rounds = 6 + 52 // (n + 1)
    total = (rounds * DELTA) & MASK32

    while total:
        e = (total >> 2) & 3
        for p in range(n, 0, -1):
            z = words[p - 1]
            mx = (((z >> 5 ^ y << 2) + (y >> 3 ^ z << 4))
                  ^ ((total ^ y) + (key_words[(p & 3) ^ e] ^ z)))
            words[p] = (words[p] - mx) & MASK32
            y = words[p]

        z = words[n]
        mx = (((z >> 5 ^ y << 2) + (y >> 3 ^ z << 4))
              ^ ((total ^ y) + (key_words[e] ^ z)))
        words[0] = (words[0] - mx) & MASK32
        y = words[0]
        total = (total - DELTA) & MASK32

    plain_size = words[-1]
    padded_size = (len(words) - 1) * 4
    if not padded_size - 3 <= plain_size <= padded_size:
        raise ValueError("XXTEA decoded length is invalid; wrong key or format")

    return struct.pack(f"<{len(words)}I", *words)[:plain_size]


def decode_file(path: Path) -> bytes:
    return gzip.decompress(decrypt_xxtea(path.read_bytes()))


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE,
                        help="assets root containing .jsc files")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT,
                        help="directory for decoded .js files and report")
    parser.add_argument("--overwrite", action="store_true",
                        help="replace an existing decoded file if its contents differ")
    args = parser.parse_args()

    source = args.source.resolve()
    output = args.output.resolve()
    if not source.is_dir():
        parser.error(f"source directory does not exist: {source}")

    files = sorted(source.rglob("*.jsc"))
    if not files:
        parser.error(f"no .jsc files found under: {source}")

    entries = []
    for path in files:
        decoded = decode_file(path)
        relative = path.relative_to(source).with_suffix(".js")
        destination = output / relative

        if destination.exists():
            current = destination.read_bytes()
            if current != decoded and not args.overwrite:
                raise SystemExit(
                    f"refusing to replace different output: {destination}\n"
                    "Pass --overwrite to replace decoded output files."
                )
            if current == decoded:
                status = "unchanged"
            else:
                destination.write_bytes(decoded)
                status = "replaced"
        else:
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes(decoded)
            status = "written"

        entries.append({
            "source": str(path.relative_to(source)),
            "output": str(destination.relative_to(output)),
            "source_bytes": path.stat().st_size,
            "output_bytes": len(decoded),
            "sha256": sha256(decoded),
            "status": status,
        })

    report = {
        "method": "XXTEA then gzip decompression",
        "key": KEY.decode("ascii"),
        "source_root": str(source),
        "output_root": str(output),
        "count": len(entries),
        "decoded_at_local": datetime.now().astimezone().isoformat(timespec="seconds"),
        "files": entries,
    }
    output.mkdir(parents=True, exist_ok=True)
    (output / "decode-report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    print(f"Decoded/verified {len(entries)} JSC files into {output}")
    print(f"Report: {output / 'decode-report.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
