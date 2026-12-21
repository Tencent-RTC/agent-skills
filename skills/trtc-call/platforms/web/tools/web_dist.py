"""Inspect the actual client build without printing any source or credentials."""
import argparse
import json
from pathlib import Path
import re

MARKERS = {
    "test_identity": "/__local_identity",
    "test_panel": "trtc-quick-test",
    "test_notice": "data-call-test-warning",
    "test_config": "call-test.local.json",
    "test_library": "tls-sig-api-v2",
}


def inspect(folder):
    issues = set()
    count = 0
    for path in folder.rglob("*"):
        if path.is_symlink() or not path.is_file():
            continue
        if path.suffix.lower() not in {".js", ".mjs", ".cjs", ".html", ".css", ".json", ".map"}:
            continue
        count += 1
        source = path.read_text(encoding="utf-8", errors="replace")
        for name, marker in MARKERS.items():
            if marker in source or path.name == marker:
                issues.add(name)
        if re.search(r"""(?i)\b(?:sdk_?)?secret_?key['"]?\s*[:=]\s*['"][^'"]{8,}['"]""", source):
            issues.add("possible_secret")
    if not count:
        issues.add("no_build_files")
    return {"checked": count, "issues": sorted(issues)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("client_build", type=Path)
    result = inspect(parser.parse_args().client_build)
    print(json.dumps(result))
    raise SystemExit(bool(result["issues"]))
