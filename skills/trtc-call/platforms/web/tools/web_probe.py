"""Read-only Call Web host detection. No package scripts are executed."""
import argparse
import json
import os
from pathlib import Path
import re

IGNORE = {"node_modules", "dist", "build", "coverage", "vendor", "out", "target"}
PACKAGES = {"vue3": "@trtc/calls-uikit-vue", "react18": "@trtc/calls-uikit-react"}


def walk(root, depth=6):
    for folder, dirs, names in os.walk(root):
        path = Path(folder)
        dirs[:] = sorted(d for d in dirs if not d.startswith(".") and d not in IGNORE
                         and len(path.relative_to(root).parts) < depth)
        yield path, names


def manifest(path):
    if path.is_symlink() or not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, OSError):
        return {}
    return data if isinstance(data, dict) else {}


def major(spec):
    match = re.fullmatch(r"[\^~]?(\d+)(?:\.(?:\d+|x|\*)){0,2}", str(spec).strip())
    return int(match[1]) if match else None


def candidate(path):
    package = manifest(path / "package.json")
    deps = {}
    for key in ("devDependencies", "dependencies"):
        if isinstance(package.get(key), dict):
            deps.update(package[key])
    if "react-native" in deps or (path / "pubspec.yaml").exists():
        return None
    frameworks = [key for key in ("react", "vue") if key in deps]
    if not frameworks:
        return None
    if len(frameworks) != 1:
        return {"status": "ambiguous", "reason": "mixed_frameworks"}
    key = frameworks[0]
    version = major(deps[key])
    framework = key + str(version or "?")
    entries = []
    for folder in (path, path / "src"):
        if folder.is_symlink() or not folder.is_dir():
            continue
        entries.extend(str(p.relative_to(path)) for p in folder.iterdir()
                       if p.is_file() and not p.is_symlink()
                       and re.fullmatch(r"(main|index|App|app)\.[jt]sx?|App\.vue", p.name))
    # Vite can reference a custom module rather than main.ts or App.vue.
    html = path / "index.html"
    if not entries and html.is_file() and not html.is_symlink():
        page = html.read_text(encoding="utf-8", errors="replace")
        for tag in re.findall(r"<script\b[^>]*>", re.sub(r"<!--[\s\S]*?-->", "", page), re.I):
            if not re.search(r"""\stype\s*=\s*["']module["']""", tag, re.I):
                continue
            match = re.search(r"""\ssrc\s*=\s*["'](?:\./|/)?([\w./-]+\.[jt]sx?)["']""", tag)
            if not match:
                continue
            file = path / match[1]
            if Path(match[1]).is_absolute():
                continue
            if ".." in file.parts or file.resolve() != file or not file.is_file():
                continue
            entries.append(str(file.relative_to(path)))
    manager = [pm for name, pm in (("pnpm-lock.yaml", "pnpm"), ("yarn.lock", "yarn"),
                                   ("package-lock.json", "npm"), ("bun.lock", "bun"),
                                   ("bun.lockb", "bun")) if (path / name).is_file()]
    status = "supported"
    if framework not in PACKAGES or (key == "react" and major(deps.get("react-dom")) != 18):
        status = "unsupported"
    elif not entries:
        status = "unknown"
    elif len(manager) > 1:
        status = "ambiguous"
    scripts = package.get("scripts") or {}
    return {"status": status, "framework": framework, "entries": sorted(entries),
            "managers": manager, "kit": PACKAGES.get(framework),
            "installed": [p for p in PACKAGES.values() if p in deps],
            "scripts": [s for s in ("typecheck", "build") if s in scripts]}


def probe(root):
    if (root / "pubspec.yaml").exists() or (root.name == "web" and (root.parent / "pubspec.yaml").exists()):
        return {"status": "unsupported", "reason": "flutter"}
    found = {}
    for path, names in walk(root, 4):
        if "package.json" in names:
            info = candidate(path)
            if info:
                found[str(path.relative_to(root))] = info
    if len(found) != 1:
        return {"status": "ambiguous" if found else "unknown", "candidates": sorted(found)}
    name, info = next(iter(found.items()))
    return dict(info, path=name)


def main(operation):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    result = operation(parser.parse_args().project.resolve())
    print(json.dumps(result, ensure_ascii=False, indent=2))
    raise SystemExit(0 if result["status"] in {"supported", "reviewed", "static_ok"} else 1)


if __name__ == "__main__":
    main(probe)
