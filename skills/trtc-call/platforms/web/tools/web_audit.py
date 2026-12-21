"""Return paths and counts only. Never emit source or credential values."""
import re
from pathlib import Path
from web_probe import main, probe, walk

PATTERNS = {
    "mount": r"<TUICallKit(?:\s|/|>)",
    "init": r"\bTUICallKitAPI\s*\.\s*init\s*\(",
    "exit": r"\bTUICallKitAPI\s*\.\s*destroyed\s*\(",
    "dial": r"\bTUICallKitAPI\s*\.\s*calls\s*\(",
    "recipients": r"\buserIDList\b",
    "local_identity": r"/__local_identity\b",
    "local_notice": r'<p\b[^>]*data-call-test-warning="true"[^>]*>\s*[^<\s][^<]+</p>',
    "credential_risk": r"(?i)\b(?:\w*_)?(?:sdk_?)?secret_?key\b|\buserSig\s*[:=]\s*['\"][^'\"]{12,}",
}


# Ignore comments while preserving quoted URLs and Vue/JSX attributes.
TOKEN = re.compile(r"""(?:'(?:\\.|[^'\\\n])*'|"(?:\\.|[^"\\\n])*"|`(?:\\.|[^`\\])*`)|(?P<comment>//[^\n]*|/\*[\s\S]*?\*/|<!--[\s\S]*?-->)""")
WARNINGS = ("Never use it in production.", "请勿用于生产环境。")


def notice_present(source, file):
    for match in re.finditer(PATTERNS["local_notice"], source):
        tag = match.group()
        if any(w in tag for w in WARNINGS):
            return True
        if "t.warning" not in tag:
            continue
        for ext in (".ts", ".js"):
            strings = file.with_name("quick-test" + ext)
            if strings.is_file() and not strings.is_symlink():
                text = TOKEN.sub(strip_comment, strings.read_text(encoding="utf-8", errors="replace"))
                if all(w in text for w in WARNINGS):
                    return True
    return False


def strip_comment(match):
    return " " if match.group("comment") else match.group()


def audit(root):
    result = probe(root)
    if result["status"] != "supported":
        return result
    host = root / result["path"]
    hits = {name: [] for name in PATTERNS}
    for folder, names in walk(host, 12):
        # Skip nested workspaces without using pathlib parent slices (Python 3.9).
        parent = folder
        while parent != host and not (parent / "package.json").exists():
            parent = parent.parent
        if parent != host:
            continue
        for name in sorted(names):
            file = folder / name
            if (file.is_symlink() or not file.is_file() or name.startswith(".")
                    or not re.search(r"\.(?:[cm]?[jt]sx?|vue)$", name)
                    or re.search(r"\.(?:d\.ts|spec\.[jt]sx?|test\.[jt]sx?)$", name)):
                continue
            source = file.read_text(encoding="utf-8", errors="replace")
            # Only the exact bundled dev plugin reads the key outside the browser.
            bundled_plugin = False
            if file == host / "call-test-plugin.mjs":
                guide = Path(__file__).resolve().parents[1] / "playbooks/local-signing.md"
                if guide.is_file():
                    sample = guide.read_text(encoding="utf-8").partition("```js\n")[2].partition("```")[0]
                    bundled_plugin = bool(sample.strip()) and source.strip() == sample.strip()
            clean = TOKEN.sub(strip_comment, source)
            code = TOKEN.sub(" ", source)
            for key, pattern in PATTERNS.items():
                if key == "local_notice":
                    if notice_present(clean, file):
                        hits[key].append(str(file.relative_to(host)))
                    continue
                if key == "credential_risk" and bundled_plugin:
                    continue
                target = code if key in {"mount", "init", "dial", "exit", "recipients"} else clean
                hits[key].extend([str(file.relative_to(host))] * len(re.findall(pattern, target)))
    issues = [f"duplicate_{key}" for key in ("mount", "init") if len(hits[key]) > 1]
    if hits["credential_risk"]:
        issues.append("credential_risk")
    if any(p != result["kit"] for p in result["installed"]):
        issues.append("framework_mismatch")
    result.update(hits=hits, issues=issues, status="review" if issues else "reviewed")
    return result


if __name__ == "__main__":
    main(audit)
