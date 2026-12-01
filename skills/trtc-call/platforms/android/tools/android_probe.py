#!/usr/bin/env python3
"""Deterministically inspect an Android (Gradle) project before TRTC Call integration.

Read-only. Only reports whether keys exist in local.properties; never prints any value from it.
Gradle files are analysed with plain-text heuristics (no Gradle run), so every "existing" flag means
"the text pattern was found", not "Gradle resolved it".
"""

from __future__ import annotations

import argparse
import fnmatch
import io
import json
import os
import re
import shutil
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Optional

SCHEMA_VERSION = 1
MIN_SDK_REQUIRED = 21
COMPILE_SDK_RECOMMENDED = 34

# 构建产物、IDE 目录、AI 助手装 skill 的目录（里面带有模板文件，不是用户代码）都不参与探测。
SKIP_DIRS = {".git", ".gradle", ".idea", ".cxx", "node_modules", ".trtc-call", ".trtc-skill-state",
             ".claude", ".codex", ".cursor", ".codebuddy", ".agents"}

TUICALLKIT_MODULE = ":tuicallkit-kt"
ATOMIC_X_MODULE = ":atomic_x"
TUICALLKIT_DIR = "call/tuicallkit-kt"
ATOMIC_X_DIR = "atomic_x"
DEBUG_USERSIG_REL = ("call/tuicallkit-kt/src/main/java/com/tencent/qcloud/tuikit/tuicallkit/debug/"
                     "GenerateTestUserSig.kt")
CALL_ACTIVITY = "com.tencent.qcloud.tuikit.tuicallkit.call.callview.CallActivity"
ANDROID_NS = "{http://schemas.android.com/apk/res/android}"


def call_theme(root: Path, app_dir: Path) -> dict:
    """Conservative resource analysis, not a replacement for Manifest Merger/runtime.

    Examine every local values qualifier. Unknown external resources, cycles,
    placeholders and variant overlays remain unknown rather than passing by name.
    """
    def manifest(path):
        try:
            return ET.fromstring(read_text(path))
        except ET.ParseError:
            return None

    host = manifest(app_dir / "src/main/AndroidManifest.xml")
    if host is None or host.find("application") is None:
        return {"status": "unknown", "theme": None, "source": "manifest_unavailable"}
    application = host.find("application")
    selected = application.get(ANDROID_NS + "theme")
    source = "application"
    library = manifest(root / TUICALLKIT_DIR / "src/main/AndroidManifest.xml")
    if library is not None and library.find("application") is not None:
        for activity in library.find("application").findall("activity"):
            if activity.get(ANDROID_NS + "name") in (CALL_ACTIVITY, ".call.callview.CallActivity"):
                if activity.get(ANDROID_NS + "theme"):
                    selected = activity.get(ANDROID_NS + "theme")
                    source = "library_activity"
    for activity in application.findall("activity"):
        if activity.get(ANDROID_NS + "name") == CALL_ACTIVITY and activity.get(ANDROID_NS + "theme"):
            selected = activity.get(ANDROID_NS + "theme")
            source = "host_activity"

    definitions = {}
    incomplete = False
    # App resources override a library's resource with the same name/qualifier.
    for res in [root / TUICALLKIT_DIR / "src/main/res", app_dir / "src/main/res"]:
        for path in sorted(res.glob("values*/*.xml")):
            try:
                resource = ET.fromstring(read_text(path))
            except ET.ParseError:
                incomplete = True
                continue
            for item in resource:
                name = item.get("name")
                if not name:
                    continue
                parent = None
                if item.tag == "style":
                    parent = item.get("parent")
                    if parent is None and "." in name:
                        parent = name.rsplit(".", 1)[0]
                elif item.tag == "item" and item.get("type") == "style":
                    parent = (item.text or "").strip()
                else:
                    continue
                definitions.setdefault(name, {})[path.parent.name] = parent

    def resolve_theme(value, seen):
        if not value:
            return "unknown"
        if value.startswith("@android:style/") or value.startswith("android:"):
            return "incompatible"
        name = value.removeprefix("@style/")
        if name.startswith(("@", "?", "$")) or name in seen:
            return "unknown"
        if name in definitions:
            states = {resolve_theme(parent, seen | {name}) for parent in definitions[name].values()}
            return "incompatible" if "incompatible" in states else ("compatible" if states == {"compatible"} else "unknown")
        for base in ["Theme.AppCompat", "Theme.MaterialComponents", "Theme.Material3"]:
            if name == base or name.startswith(base + "."):
                return "compatible"
        return "unknown"

    status = resolve_theme(selected, set())
    # Build-type/flavor manifests and resources require the actual merged variant.
    overlays = any(path.parent.name != "main" for path in (app_dir / "src").glob("*/AndroidManifest.xml"))
    variant_resources = any(path.parent.name != "main" for path in (app_dir / "src").glob("*/res"))
    if overlays or variant_resources or incomplete:
        status = "unknown"
    return {"status": status, "theme": selected, "source": source,
            "variant_overlays": overlays or variant_resources, "resource_parse_incomplete": incomplete}


def atomicx_default(directory: Path) -> Optional[str]:
    build = find_build_file(directory)
    versions = set(re.findall(r"io\.trtc\.uikit:atomicx-core:([\w.\-+]+)", strip_comments(read_text(build)))) if build else set()
    return versions.pop() if len(versions) == 1 else None


# ----------------------------------------------------------------------------- text helpers

def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def _classify(text: str) -> list:
    """Per-character class for Groovy / Kotlin source: 'c' code, 's' string / char / regex literal, 'm' comment."""
    n = len(text)
    cls = ["c"] * n
    i = 0
    while i < n:
        c = text[i]
        nxt = text[i + 1] if i + 1 < n else ""
        if c == "/" and nxt == "/":
            j = text.find("\n", i)
            j = n if j == -1 else j
            cls[i:j] = ["m"] * (j - i)
            i = j
            continue
        if c == "/" and nxt == "*":
            j = text.find("*/", i + 2)
            j = n if j == -1 else j + 2
            cls[i:j] = ["m"] * (j - i)
            i = j
            continue
        if c in ("'", '"'):
            triple = text.startswith(c * 3, i)
            j = i + (3 if triple else 1)
            while j < n:
                if text[j] == "\\" and not triple:
                    j += 2
                    continue
                if triple and text.startswith(c * 3, j):
                    j += 3
                    break
                if not triple and text[j] == c:
                    j += 1
                    break
                if not triple and text[j] == "\n":
                    break
                j += 1
            j = min(j, n)
            cls[i:j] = ["s"] * (j - i)
            i = j
            continue
        if c == "/":
            k = i - 1
            while k >= 0 and text[k] in " \t":
                k -= 1
            if (k < 0 or text[k] in "(,={~:") and nxt not in ("/", "*", ""):
                j = i + 1
                while j < n and text[j] not in "/\n":
                    j += 2 if text[j] == "\\" else 1
                if j < n and text[j] == "/":  # Groovy slashy string / regex literal
                    cls[i:j + 1] = ["s"] * (j + 1 - i)
                    i = j + 1
                    continue
        i += 1
    return cls


def strip_comments(text: str) -> str:
    """Remove // and /* */ comments from Groovy / Kotlin source, keeping string literals intact."""
    cls = _classify(text)
    return "".join(ch for ch, k in zip(text, cls) if k != "m")


def block_stack_at(text: str, pos: int) -> list:
    """Names of the `name { ... }` blocks enclosing `pos` (outermost first). Ignores braces in strings."""
    cls = _classify(text)
    stack: list = []
    for i in range(min(pos, len(text))):
        if cls[i] != "c":
            continue
        c = text[i]
        if c == "{":
            head = text[max(0, i - 160):i]
            m = re.search(r"(?:getByName|named|create|maybeCreate|register)\s*\(\s*['\"](\w+)['\"]\s*\)\s*$", head)
            if not m:
                m = re.search(r"(\w+)\s*(?:\([^()]*\))?\s*$", head)
            stack.append(m.group(1) if m else "")
        elif c == "}" and stack:
            stack.pop()
    return stack


def include_modules(settings_text: str) -> list:
    """Gradle paths (':app', ':feature:x') declared by include statements in settings."""
    code = strip_comments(settings_text)
    mods: list = []
    for m in re.finditer(r"^[ \t]*include\b\s*\(?([^\n]*(?:,[ \t]*\n[^\n]*)*)", code, re.M):
        for s in re.findall(r"['\"]([^'\"]+)['\"]", m.group(1)):
            path = s if s.startswith(":") else ":" + s
            if path not in mods:
                mods.append(path)
    return mods


def project_dir_map(settings_text: str) -> dict:
    """`project(':x').projectDir = file('y')` / `new File('y')` -> {':x': 'y'}."""
    code = strip_comments(settings_text)
    mapping: dict = {}
    pat = (r"project\(\s*['\"]([^'\"]+)['\"]\s*\)\.projectDir\s*=\s*"
           r"(?:new\s+File\(|file\(|File\()\s*(?:rootDir\s*,\s*)?['\"]([^'\"]+)['\"]")
    for m in re.finditer(pat, code):
        mapping[m.group(1) if m.group(1).startswith(":") else ":" + m.group(1)] = m.group(2)
    return mapping


def module_dir(gradle_path: str, mapping: dict) -> str:
    if gradle_path in mapping:
        return mapping[gradle_path].strip("/").replace("\\", "/")
    return gradle_path.strip(":").replace(":", "/")


def find_build_file(directory: Path) -> Optional[Path]:
    for name in ("build.gradle.kts", "build.gradle"):
        p = directory / name
        if p.is_file():
            return p
    return None


def dsl_of(path: Optional[Path]) -> Optional[str]:
    if path is None:
        return None
    return "kts" if path.name.endswith(".kts") else "groovy"


def has_plugin(code: str, plugin_id: str, alias_hint: Optional[str] = None) -> bool:
    """`id("x")`, `id 'x'`, `apply plugin: 'x'`, `kotlin("android")`, or a version-catalog alias."""
    if re.search(r"['\"]" + re.escape(plugin_id) + r"['\"]", code):
        return True
    if plugin_id == "org.jetbrains.kotlin.android" and re.search(r"\bkotlin\(\s*['\"]android['\"]\s*\)", code):
        return True
    if alias_hint and re.search(r"alias\(\s*[\w.]*plugins\.[\w.]*" + alias_hint + r"[\w.]*\s*\)", code):
        return True
    return False


def int_setting(code: str, names: tuple) -> Optional[int]:
    for name in names:
        m = re.search(r"\b" + name + r"\s*(?:=|\s)\s*(\d+)\b", code)
        if m:
            return int(m.group(1))
    return None


def compile_sdk_of(code: str) -> Optional[int]:
    v = int_setting(code, ("compileSdk", "compileSdkVersion"))
    if v is not None:
        return v
    m = re.search(r"compileSdk\s*\{[^}]*release\(\s*(\d+)", code)
    return int(m.group(1)) if m else None


def properties_has_key(text: str, key: str) -> bool:
    return bool(re.search(r"^[ \t]*" + re.escape(key) + r"[ \t]*[=:]", text, re.M))


def properties_value(text: str, key: str) -> Optional[str]:
    m = re.search(r"^[ \t]*" + re.escape(key) + r"[ \t]*[=:][ \t]*(.*?)[ \t]*$", text, re.M)
    return m.group(1) if m else None


def gitignore_covers(root: Path, entry: str) -> bool:
    gi = root / ".gitignore"
    if not gi.is_file():
        return False
    if (root / ".git").exists():
        try:
            result = subprocess.run(
                ["git", "-c", "core.excludesFile=" + os.devnull, "-C", str(root),
                 "check-ignore", "--no-index", "--quiet", "--", entry],
                capture_output=True, timeout=3, check=False)
            if result.returncode in (0, 1):
                return result.returncode == 0
        except (OSError, subprocess.SubprocessError):
            pass
    # A project need not be a Git repository yet. Apply root-file rules in
    # order, including negations, instead of accepting any earlier match.
    ignored = False
    for raw in read_text(gi).splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        negate = line.startswith("!")
        pattern = line[1:] if negate else line
        if not pattern.endswith("/") and fnmatch.fnmatchcase(entry, pattern.lstrip("/")):
            ignored = not negate
    return ignored


def manifest_tools_attributes(text: str) -> tuple:
    """Inspect actual XML attributes; comments and quote style are not config."""
    tools_ns = "http://schemas.android.com/tools"
    try:
        tree = ET.fromstring(text)
        namespaces = [value for _, value in ET.iterparse(io.StringIO(text), events=("start-ns",))]
        application = tree.find("application")
        replace = application.get("{" + tools_ns + "}replace", "") if application is not None else ""
        return any(uri == tools_ns for _, uri in namespaces), "android:allowBackup" in {
            value.strip() for value in replace.split(",")}
    except ET.ParseError:
        return False, False


# ----------------------------------------------------------------------------- main probe

def _host_language(app_dir: Path) -> str:
    kt = java = False
    src = app_dir / "src"
    if src.is_dir():
        for dirpath, dirnames, filenames in os.walk(src):
            dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and d != "build"]
            for f in filenames:
                if f.endswith(".kt"):
                    kt = True
                elif f.endswith(".java"):
                    java = True
    if kt and java:
        return "mixed"
    if kt:
        return "kotlin"
    if java:
        return "java"
    return "unknown"


def _is_application_module(build_file: Path) -> bool:
    code = strip_comments(read_text(build_file))
    return has_plugin(code, "com.android.application", "application")


def probe(root: Path, app_module: Optional[str] = None) -> dict:
    root = root.resolve()
    blockers: list = []
    warnings: list = []
    profile: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION, "platform": "android", "project_root": str(root),
        "dsl": None, "settings_dsl": None, "app_dsl": None,
        "settings_file": None, "root_build_file": None, "root_plugin_style": "unknown",
        "app_module": None, "app_modules": [], "app_build_file": None, "app_manifest": None,
        "min_sdk": None, "compile_sdk": None, "host_language": "unknown",
        "git_available": shutil.which("git") is not None,
        "existing": {}, "blockers": blockers, "warnings": warnings,
    }

    settings = next((root / n for n in ("settings.gradle.kts", "settings.gradle") if (root / n).is_file()), None)
    if settings is None:
        blockers.append({"code": "no-gradle-project",
                         "message": "项目根目录下没有 settings.gradle(.kts)，不是 Gradle 工程根，或打开的是 app 子目录。"})
        return profile
    profile["settings_file"] = settings.name
    profile["settings_dsl"] = dsl_of(settings)
    settings_text = read_text(settings)
    included = include_modules(settings_text)
    mapping = project_dir_map(settings_text)

    root_build = find_build_file(root)
    root_code = strip_comments(read_text(root_build)) if root_build else ""
    if root_build:
        profile["root_build_file"] = root_build.name

    # 应用模块：include 进来的、应用了 com.android.application 的模块
    apps: list = []
    for gp in included:
        d = module_dir(gp, mapping)
        bf = find_build_file(root / d)
        if bf is not None and _is_application_module(bf):
            apps.append(d)
    profile["app_modules"] = apps
    if not apps:
        blockers.append({"code": "no-app-module",
                         "message": "没有找到应用模块（没有应用了 com.android.application 插件的模块）；本流程只处理 App 工程。"})
        return profile
    chosen = apps[0]
    if app_module:
        wanted = app_module.strip("/").replace(":", "/")
        if wanted not in apps:
            blockers.append({"code": "app-module-not-found",
                             "message": f"指定的应用模块 {app_module} 不存在，可选：{apps}。"})
            return profile
        chosen = wanted
    elif len(apps) > 1:
        warnings.append({"code": "multiple-app-modules",
                         "message": f"有多个应用模块：{apps}，默认取 {apps[0]}，请向用户确认要接入哪一个，再带 --app-module 重跑。"})
    profile["app_module"] = chosen
    app_dir = root / chosen
    app_build = find_build_file(app_dir)
    assert app_build is not None
    app_code = strip_comments(read_text(app_build))
    profile["app_build_file"] = f"{chosen}/{app_build.name}"
    profile["app_dsl"] = dsl_of(app_build)
    profile["dsl"] = profile["app_dsl"]
    manifest = app_dir / "src" / "main" / "AndroidManifest.xml"
    profile["app_manifest"] = f"{chosen}/src/main/AndroidManifest.xml" if manifest.is_file() else None
    profile["host_language"] = _host_language(app_dir)
    profile["call_theme"] = call_theme(root, app_dir)
    theme_status = profile["call_theme"]["status"]
    if theme_status != "compatible":
        warnings.append({"code": "call-theme-" + theme_status,
                         "message": ("通话页面继承的主题不兼容 AppCompat，启动可能崩溃；预览中单独配置通话 Activity 的主题，不替换整个 App 主题。"
                                     if theme_status == "incompatible" else
                                     "无法静态确认通话页面的 AppCompat 主题兼容性；需要核对合并 Manifest 和资源继承，并实际启动页面验证。")})

    # 根构建文件的插件声明方式
    if re.search(r"^\s*plugins\s*\{", root_code, re.M):
        profile["root_plugin_style"] = "plugins-block"
    elif re.search(r"\bbuildscript\s*\{", root_code):
        profile["root_plugin_style"] = "buildscript"
    if profile["root_plugin_style"] == "buildscript":
        warnings.append({"code": "root-plugin-style-buildscript",
                         "message": "根构建文件用 buildscript { classpath } 声明插件，这种写法没有验证过，不会自动修改。"})

    profile["min_sdk"] = int_setting(app_code, ("minSdk", "minSdkVersion"))
    profile["compile_sdk"] = compile_sdk_of(app_code)
    if profile["min_sdk"] is not None and profile["min_sdk"] < MIN_SDK_REQUIRED:
        warnings.append({"code": "min-sdk-too-low",
                         "message": f"App 的 minSdk 是 {profile['min_sdk']}，低于 {MIN_SDK_REQUIRED}，需要用户自己调高。"})
    if profile["compile_sdk"] is not None and profile["compile_sdk"] < COMPILE_SDK_RECOMMENDED:
        warnings.append({"code": "compile-sdk-low",
                         "message": f"App 的 compileSdk 是 {profile['compile_sdk']}，低于 {COMPILE_SDK_RECOMMENDED}，没有验证过。"})

    gp_text = read_text(root / "gradle.properties")
    androidx = properties_value(gp_text, "android.useAndroidX")
    use_androidx = "missing" if androidx is None else ("true" if androidx.lower() == "true" else "false")
    if use_androidx == "false":
        warnings.append({"code": "use-androidx-false",
                         "message": "gradle.properties 里 android.useAndroidX 是 false，两个源码模块需要它为 true，不会自动修改。"})

    atomic_dir = (root / ATOMIC_X_DIR).is_dir()
    tuicall_dir = (root / TUICALLKIT_DIR).is_dir()
    atomic_default = atomicx_default(root / ATOMIC_X_DIR)
    call_default = atomicx_default(root / TUICALLKIT_DIR)
    in_settings_tuicall = TUICALLKIT_MODULE in included
    in_settings_atomic = ATOMIC_X_MODULE in included
    mapped = mapping.get(TUICALLKIT_MODULE)
    projectdir_ok = bool(mapped and mapped.strip("/") == TUICALLKIT_DIR)
    projectdir_other = bool(in_settings_tuicall and mapped and mapped.strip("/") != TUICALLKIT_DIR)

    if (atomic_dir and not in_settings_atomic) or (tuicall_dir and not in_settings_tuicall):
        which = [d for d, present, inc in ((ATOMIC_X_DIR, atomic_dir, in_settings_atomic),
                                           (TUICALLKIT_DIR, tuicall_dir, in_settings_tuicall))
                 if present and not inc]
        warnings.append({"code": "import-dir-conflict",
                         "message": f"目录 {', '.join(which)} 已存在，但没有被 settings 引用，不能确定它是不是官方源码，不会覆盖。"})
    if in_settings_tuicall:
        warnings.append({"code": "tuicallkit-already-present",
                         "message": "工程里已经有 :tuicallkit-kt（可能来自 Chat 的集成）。不重复导入，只补缺项。"})
    if re.search(r"\b(?:isMinifyEnabled|minifyEnabled)\s*=?\s*true\b", app_code):
        warnings.append({"code": "release-minify-enabled",
                         "message": "app 构建文件里开启了混淆，开混淆后的运行结果没有验证过。"})

    already_imported = atomic_dir and tuicall_dir and in_settings_atomic and in_settings_tuicall
    if not profile["git_available"] and not already_imported:
        blockers.append({"code": "no-git",
                         "message": "本机没有 git，无法克隆官方源码。请先安装 git，或自己把 atomic_x 和 call/tuicallkit-kt 复制到工程根目录。"})

    proguard = app_dir / "proguard-rules.pro"
    proguard_text = strip_comments(read_text(proguard)) if proguard.is_file() else ""
    manifest_text = read_text(manifest) if manifest.is_file() else ""
    has_tools_ns, replaces_allow_backup = manifest_tools_attributes(manifest_text)
    lp_text = read_text(root / "local.properties")  # 只用于判断键是否存在，值不保留、不输出
    sdk_key = properties_has_key(lp_text, "call.sdkAppId")
    secret_key = properties_has_key(lp_text, "call.secretKey")
    del lp_text

    profile["existing"] = {
        "atomic_x_dir": atomic_dir,
        "tuicallkit_dir": tuicall_dir,
        "settings_includes_tuicallkit": in_settings_tuicall,
        "settings_includes_atomic_x": in_settings_atomic,
        "settings_tuicallkit_projectdir_ok": projectdir_ok,
        "settings_tuicallkit_projectdir_other": projectdir_other,
        "app_depends_tuicallkit": bool(re.search(r"project\(\s*['\"]" + re.escape(TUICALLKIT_MODULE) + r"['\"]\s*\)", app_code)),
        "app_depends_atomic_x": bool(re.search(r"project\(\s*['\"]" + re.escape(ATOMIC_X_MODULE) + r"['\"]\s*\)", app_code)),
        "atomicx_core_sdk_overridden": properties_has_key(gp_text, "atomicxCoreSdk") or "atomicxCoreSdk" in root_code,
        "atomicx_core_defaults_consistent": atomic_default is not None and atomic_default == call_default,
        "tuicallkit_debug_usersig": (root / DEBUG_USERSIG_REL).is_file(),
        "root_has_kotlin_plugin": has_plugin(root_code, "org.jetbrains.kotlin.android", "kotlin[\\w.]*android"),
        "root_has_library_plugin": has_plugin(root_code, "com.android.library", "library"),
        "use_androidx": use_androidx,
        "manifest_has_tools_ns": has_tools_ns,
        "manifest_replace_allow_backup": replaces_allow_backup,
        "proguard_file_exists": proguard.is_file(),
        "proguard_keep_tencent": bool(re.search(r"-keep\s+class\s+com\.tencent\.\*\*\s*\{\s*\*\s*;?\s*\}", proguard_text)),
        "build_config_injected": bool(re.search(r"SDK_APP_ID", app_code) and re.search(r"SECRET_KEY", app_code)),
        "local_properties_exists": (root / "local.properties").is_file(),
        "local_properties_has_sdkappid_key": sdk_key,
        "local_properties_has_secretkey_key": secret_key,
        "gitignore_has_local_properties": gitignore_covers(root, "local.properties"),
        "is_git_repo": (root / ".git").exists(),
    }
    return profile


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--project-root", type=Path, required=True)
    p.add_argument("--output", type=Path)
    p.add_argument("--app-module", help="有多个应用模块时，用户选定的那个（模块目录名，如 app）")
    return p


def main() -> int:
    args = _build_parser().parse_args()
    profile = probe(args.project_root, app_module=args.app_module)
    out = json.dumps(profile, ensure_ascii=False, indent=2, sort_keys=True)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(out + "\n", encoding="utf-8")
    print(out)
    return 0 if not profile["blockers"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
