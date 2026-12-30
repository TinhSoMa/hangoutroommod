# Haunted Room 1.10000.48: decoded scripts

This folder contains readable JavaScript decoded from all 21 `.jsc` files in
the extracted universal APK. The original APK and `.jsc` files are unchanged.

The decode is scoped to Cocos scripts. It does not decompile every DEX/native
library or convert media and other assets into source code. Those files remain
in their existing `build/base-universal-decoded/` extraction.

Run from the project root to verify or regenerate the JavaScript:

```powershell
python reverse/tools/decrypt_cocos_jsc.py
```

Matching existing output files are left untouched. If an output file differs,
the script stops; pass `--overwrite` only when you intend to replace decoded
JavaScript files. The generated file list and SHA-256 hashes are recorded in
`decode-report.json`.
