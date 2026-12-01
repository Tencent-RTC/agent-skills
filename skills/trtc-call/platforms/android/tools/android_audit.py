#!/usr/bin/env python3
"""Snapshot / audit an Android project around an apply step.

Purpose: detect files that changed but were not part of what the user confirmed, and never allow
Gradle wrapper settings, the version catalog or signing files to be modified. Output contains only
relative paths and statuses, never file content.

Safety: local.properties (may hold a user-filled SecretKey) and similar credential files are recorded
as "present" only; their content is neither read nor hashed.
"""

from __future__ import annotations

import argparse
import fnmatch
import hashlib
import json
import os
import sys
from pathlib import Path, PurePosixPath

try:
    from android_probe import SKIP_DIRS
except ImportError:  # pragma: no cover
    from .android_probe import SKIP_DIRS  # type: ignore

SCHEMA_VERSION = 1
SNAPSHOT_SKIP_DIRS = set(SKIP_DIRS) | {"captures"}
SNAPSHOT_SKIP_FILES = {".trtc-session.yaml", ".DS_Store"}
PRESENCE_ONLY_NAMES = {"local.properties", "keystore.properties", ".env"}
PRESENCE_ONLY_PATTERNS = ("secrets.*", ".env.*")
FORBIDDEN_EXACT = {"gradle/wrapper/gradle-wrapper.properties", "gradle/libs.versions.toml"}
FORBIDDEN_PATTERNS = ("*.jks", "*.keystore")
MAX_HASH_BYTES = 5 * 1024 * 1024


class AuditError(RuntimeError):
    pass


def _presence_only(name: str) -> bool:
    return name in PRESENCE_ONLY_NAMES or any(fnmatch.fnmatch(name, pat) for pat in PRESENCE_ONLY_PATTERNS)


def _digest(path: Path) -> str:
    if _presence_only(path.name):
        return "present"
    size = path.stat().st_size
    if size > MAX_HASH_BYTES:
        return f"size:{size}"
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return "sha256:" + h.hexdigest()


def _is_forbidden(rel: str) -> bool:
    name = PurePosixPath(rel).name
    return rel in FORBIDDEN_EXACT or any(fnmatch.fnmatch(name, pat) for pat in FORBIDDEN_PATTERNS)


def snapshot(root: Path) -> dict:
    root = root.resolve()
    files: dict = {}
    for dirpath, dirnames, filenames in os.walk(root):
        here = Path(dirpath)
        has_gradle = (here / "build.gradle").is_file() or (here / "build.gradle.kts").is_file()
        # `build/` 只在它所属的模块（同级有 build.gradle）里才当构建产物跳过，避免漏掉名叫 build 的源码包
        dirnames[:] = sorted(d for d in dirnames
                             if d not in SNAPSHOT_SKIP_DIRS and not (d == "build" and (has_gradle or here == root)))
        for name in sorted(filenames):
            p = here / name
            if p.is_symlink() or name in SNAPSHOT_SKIP_FILES:
                continue
            rel = PurePosixPath(*p.relative_to(root).parts).as_posix()
            files[rel] = _digest(p)
    return {"schema_version": SCHEMA_VERSION, "project_root": str(root), "files": files}


def _normalize(entry: str, what: str) -> str:
    p = PurePosixPath(entry.replace("\\", "/"))
    if p.is_absolute() or ".." in p.parts or not p.parts:
        raise AuditError(f"{what} 必须是项目内的相对路径：{entry!r}")
    return p.as_posix()


def audit(root: Path, baseline: dict, allow: list, allow_dir: list) -> dict:
    root = root.resolve()
    if baseline.get("schema_version") != SCHEMA_VERSION:
        raise AuditError("baseline 的 schema_version 不匹配，请重新生成")
    if Path(baseline.get("project_root", "")).resolve() != root:
        raise AuditError("baseline 不属于当前项目根目录")
    allowed = {_normalize(a, "--allow") for a in allow}
    allowed_dirs = [_normalize(d, "--allow-dir").rstrip("/") + "/" for d in allow_dir]
    before = baseline["files"]
    after = snapshot(root)["files"]

    created = sorted(set(after) - set(before))
    deleted = sorted(set(before) - set(after))
    modified = sorted(p for p in set(before) & set(after) if before[p] != after[p])
    kind = {**{p: "created" for p in created}, **{p: "deleted" for p in deleted},
            **{p: "modified" for p in modified}}
    changed = sorted(kind)

    def is_allowed(rel: str) -> bool:
        return rel in allowed or any(rel.startswith(d) for d in allowed_dirs)

    forbidden = [{"path": p, "status": kind[p], "reason": "protected-file-changed"}
                 for p in changed if _is_forbidden(p)]
    forbidden_paths = {f["path"] for f in forbidden}
    unplanned = [{"path": p, "status": kind[p]} for p in changed
                 if p not in forbidden_paths and not is_allowed(p)]
    planned = [{"path": p, "status": kind[p]} for p in changed
               if p not in forbidden_paths and is_allowed(p)]
    allowed_unchanged = sorted(a for a in allowed if a not in kind)

    if not changed:
        status = "no-op"
    elif not unplanned and not forbidden:
        status = "matched"
    else:
        status = "diverged"
    return {
        "schema_version": SCHEMA_VERSION, "status": status,
        "summary": {"changed": len(changed), "planned": len(planned),
                    "unplanned": len(unplanned), "forbidden": len(forbidden)},
        "changes": {"planned": planned, "unplanned": unplanned, "forbidden": forbidden},
        "allowed_but_unchanged": allowed_unchanged,
    }


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    s = sub.add_parser("snapshot")
    s.add_argument("--project-root", type=Path, required=True)
    s.add_argument("--output", type=Path, required=True)
    a = sub.add_parser("audit")
    a.add_argument("--project-root", type=Path, required=True)
    a.add_argument("--baseline", type=Path, required=True)
    a.add_argument("--allow", action="append", default=[])
    a.add_argument("--allow-dir", action="append", default=[])
    a.add_argument("--output", type=Path, help="把审计结果另存为 JSON（目录不存在会创建）")
    return p


def _err(message: str) -> int:
    print(json.dumps({"status": "error", "message": message}, ensure_ascii=False), file=sys.stderr)
    return 2


def main() -> int:
    args = _build_parser().parse_args()
    try:
        if args.command == "snapshot":
            snap = snapshot(args.project_root)
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(json.dumps(snap, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                                   encoding="utf-8")
            print(json.dumps({"status": "ok", "file_count": len(snap["files"])}, ensure_ascii=False))
            return 0
        baseline = json.loads(args.baseline.read_text(encoding="utf-8"))
        result = audit(args.project_root, baseline, args.allow, args.allow_dir)
    except (AuditError, OSError, json.JSONDecodeError) as exc:
        return _err(str(exc))
    if args.output:
        try:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
                                   encoding="utf-8")
        except OSError as exc:
            return _err(f"无法写入审计结果：{exc}")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["status"] in ("matched", "no-op") else 1


if __name__ == "__main__":
    raise SystemExit(main())
