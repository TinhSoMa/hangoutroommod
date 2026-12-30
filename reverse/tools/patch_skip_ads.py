#!/usr/bin/env python3
"""Patch the native rewarded-ad bridge in an Apktool-decoded base APK.

This only edits MainActivity.playAd in generated smali. It does not touch an
installed app, APK/APKS source, or app data. Re-signing changes the package
certificate; installing that build over the stock app requires uninstalling
the stock signer first and can remove local app data.
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path


PATCHED_METHOD = '''.method private playAd(Lorg/json/JSONObject;)V
    .locals 4
    .param p1, "data"    # Lorg/json/JSONObject;

    # Report the same success callback shape as MainActivity$24$1.
    new-instance v0, Lorg/json/JSONObject;
    invoke-direct {v0}, Lorg/json/JSONObject;-><init>()V

    const-string v1, "method"
    const-string v2, "onAdsCB"
    invoke-virtual {v0, v1, v2}, Lorg/json/JSONObject;->put(Ljava/lang/String;Ljava/lang/Object;)Lorg/json/JSONObject;

    const-string v1, "result"
    const-string v2, "success"
    invoke-virtual {v0, v1, v2}, Lorg/json/JSONObject;->put(Ljava/lang/String;Ljava/lang/Object;)Lorg/json/JSONObject;

    new-instance v1, Lorg/json/JSONObject;
    invoke-direct {v1}, Lorg/json/JSONObject;-><init>()V

    const-string v2, "ad_position"
    invoke-virtual {p1, v2}, Lorg/json/JSONObject;->optString(Ljava/lang/String;)Ljava/lang/String;
    move-result-object v3
    invoke-virtual {v1, v2, v3}, Lorg/json/JSONObject;->put(Ljava/lang/String;Ljava/lang/Object;)Lorg/json/JSONObject;

    const-string v2, "data"
    invoke-virtual {v0, v2, v1}, Lorg/json/JSONObject;->put(Ljava/lang/String;Ljava/lang/Object;)Lorg/json/JSONObject;

    invoke-virtual {v0}, Lorg/json/JSONObject;->toString()Ljava/lang/String;
    move-result-object v0
    invoke-virtual {p0, v0}, Lcom/flamingo/game/MainActivity;->callJS(Ljava/lang/String;)V
    return-void
.end method'''


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--decoded", type=Path, required=True, help="Apktool output directory")
    args = parser.parse_args()
    target = args.decoded / "smali_classes22" / "com" / "flamingo" / "game" / "MainActivity.smali"
    if not target.is_file():
        raise SystemExit(f"MainActivity smali not found: {target}")

    text = target.read_text(encoding="utf-8")
    matches = list(re.finditer(
        r"(?ms)^\.method private playAd\(Lorg/json/JSONObject;\)V\s*.*?^\.end method\s*",
        text,
    ))
    if len(matches) != 1:
        raise SystemExit(f"Expected one playAd method; found {len(matches)}")
    old = matches[0].group(0)
    nested_callback = target.with_name("MainActivity$24.smali")
    if "fnadv_hasLoadedVideo" not in old or not nested_callback.is_file():
        raise SystemExit("Unexpected stock bridge; refusing to patch")
    if "onAdsCB" in old and "fnadv_hasLoadedVideo" not in old:
        raise SystemExit("playAd is already patched; refusing to patch again")

    backup = target.with_name("MainActivity.smali.stock")
    if backup.exists():
        raise SystemExit(f"Refusing to overwrite stock backup: {backup}")
    backup.write_text(text, encoding="utf-8")
    updated = text[: matches[0].start()] + PATCHED_METHOD + "\n" + text[matches[0].end() :]
    target.write_text(updated, encoding="utf-8")
    print(f"patched: {target}")
    print(f"stock backup: {backup}")
    print("behavior: playAd immediately sends onAdsCB success with the original ad_position")


if __name__ == "__main__":
    main()
