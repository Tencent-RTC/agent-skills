#!/usr/bin/env python3
"""Verify an Android TRTC Call local-dev integration (static checks only, no Gradle run).

Safety: this tool reads local.properties only to learn (a) whether call.sdkAppId / call.secretKey exist,
(b) the call.sdkAppId value, (c) whether call.secretKey is non-empty. It NEVER prints any secret value,
and for suspected secret literals it prints only file:line, never the matched text.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
from pathlib import Path
from typing import Optional

try:  # 允许作为脚本或模块使用
    from android_probe import (DEBUG_USERSIG_REL, SKIP_DIRS, TUICALLKIT_DIR, ATOMIC_X_DIR, block_stack_at,
                               find_build_file, properties_has_key, properties_value, probe, read_text,
                               strip_comments, COMPILE_SDK_RECOMMENDED, MIN_SDK_REQUIRED)
except ImportError:  # pragma: no cover
    from .android_probe import (DEBUG_USERSIG_REL, SKIP_DIRS, TUICALLKIT_DIR, ATOMIC_X_DIR, block_stack_at,  # type: ignore
                                find_build_file, properties_has_key, properties_value, probe, read_text,
                                strip_comments, COMPILE_SDK_RECOMMENDED, MIN_SDK_REQUIRED)

SCAN_SUFFIXES = {".kt", ".java", ".kts", ".gradle", ".properties", ".xml", ".json", ".yml", ".yaml",
                 ".txt", ".md", ".pro", ".toml", ".sh"}
CODE_SUFFIXES = {".kt", ".java", ".kts", ".gradle"}
MAX_SCAN_BYTES = 1024 * 1024
RULE_SECRET_ASSIGN = re.compile(r"secret[\w.\-]*[\"']?\s*[:=(,]\s*[\"'][0-9a-fA-F]{32,}[\"']", re.I)
RULE_PROPS_SECRET = re.compile(r"\bcall\.secretKey\s*=\s*[^\s#]")
RULE_HEX64_LITERAL = re.compile(r"[\"'][0-9a-fA-F]{64}[\"']")
HASH_WORDS = re.compile(r"sha-?256|checksum|digest|hash", re.I)
ATOMICX_RE = re.compile(r"io\.trtc\.uikit:atomicx-core:([\w.\-+]+)")


def _check(cid: str, ok: bool, message: str, level: str = "error") -> dict:
    return {"id": cid, "ok": bool(ok), "level": level, "message": message}


def _summarize(checks: list, extra: Optional[dict] = None) -> dict:
    failed = [c for c in checks if not c["ok"] and c["level"] == "error"]
    warned = [c for c in checks if not c["ok"] and c["level"] == "warn"]
    result = {"ok": not failed, "failed": len(failed), "warnings": len(warned), "checks": checks}
    if extra:
        result.update(extra)
    return result


def _git_ls_files(root: Path, *paths: str) -> Optional[list]:
    if not (root / ".git").exists():
        return None
    try:
        r = subprocess.run(["git", "-C", str(root), "ls-files", "--", *paths],
                           capture_output=True, text=True, timeout=30, check=False)
    except (OSError, subprocess.SubprocessError):
        return None
    if r.returncode != 0:
        return None
    return [line for line in r.stdout.splitlines() if line.strip()]


def _empty_literal(value: str) -> bool:
    v = value.strip().rstrip(")").strip().replace(" ", "")
    return v in ('"\\"\\""', "'\"\"'", '"\\"\\""', "'\\\"\\\"'", '""', "''")


def analyze_secret_fields(app_code: str) -> dict:
    """Where does buildConfigField(..., 'SECRET_KEY', ...) live, and is it empty outside `debug`?"""
    pat = re.compile(r"buildConfigField\s*\(?\s*(['\"])String\1\s*,\s*(['\"])SECRET_KEY\2\s*,\s*([^\n]*)")
    fields = []
    for m in pat.finditer(app_code):
        stack = block_stack_at(app_code, m.start())
        fields.append({"in_release": "release" in stack,
                       "in_debug": "debug" in stack and "release" not in stack,
                       "empty": _empty_literal(m.group(3))})
    leaks = [f for f in fields if not f["in_debug"] and not f["empty"]]
    return {"count": len(fields), "has_debug": any(f["in_debug"] for f in fields),
            "has_release_empty": any(f["in_release"] and f["empty"] for f in fields), "leaks": len(leaks)}


def _scan_candidates(root: Path) -> list:
    tracked = _git_ls_files(root)
    rels: list = []
    if tracked is not None:
        rels = tracked
    else:
        for dirpath, dirnames, filenames in os.walk(root):
            here = Path(dirpath)
            has_gradle = (here / "build.gradle").is_file() or (here / "build.gradle.kts").is_file()
            dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and not (d == "build" and has_gradle)]
            for f in filenames:
                rels.append((here / f).relative_to(root).as_posix())
    out = []
    for rel in rels:
        p = root / rel
        if p.name == "local.properties" or p.suffix not in SCAN_SUFFIXES:
            continue
        if any(part in SKIP_DIRS for part in Path(rel).parts):
            continue
        try:
            if not p.is_file() or p.stat().st_size > MAX_SCAN_BYTES:
                continue
        except OSError:
            continue
        out.append(p)
    return out


def scan_secret_literals(root: Path) -> list:
    """Return ['relative/path:line', ...]. Matched text is never returned."""
    hits: list = []
    for p in _scan_candidates(root):
        for i, line in enumerate(read_text(p).splitlines(), 1):
            if (RULE_SECRET_ASSIGN.search(line) or RULE_PROPS_SECRET.search(line)
                    or (p.suffix in CODE_SUFFIXES and RULE_HEX64_LITERAL.search(line) and not HASH_WORDS.search(line))):
                hits.append(f"{p.relative_to(root).as_posix()}:{i}")
    return hits


def _module_atomicx_default(root: Path) -> Optional[str]:
    bf = find_build_file(root / TUICALLKIT_DIR)
    if bf is None:
        return None
    versions = set(ATOMICX_RE.findall(read_text(bf)))
    return versions.pop() if len(versions) == 1 else None


def verify(root: Path, app_module: Optional[str], sdkappid: Optional[int], media_type: str) -> dict:
    root = root.resolve()
    prof = probe(root, app_module=app_module)
    checks: list = []
    blockers = [b for b in prof["blockers"] if b["code"] != "no-git"]  # 导入完成后不再需要 git
    if blockers:
        for b in blockers:
            checks.append(_check(f"blocker:{b['code']}", False, b["message"]))
        return _summarize(checks, {"media_type": media_type})

    ex = prof["existing"]
    app_dir = root / prof["app_module"]
    app_build = root / prof["app_build_file"]
    app_code = strip_comments(read_text(app_build))
    gp_text = read_text(root / "gradle.properties")

    # --- 源码模块与 settings
    settings_ok = (ex["settings_includes_tuicallkit"] and ex["settings_includes_atomic_x"]
                   and ex["settings_tuicallkit_projectdir_ok"])
    checks.append(_check("settings_includes_modules", settings_ok,
                         "settings 已包含 :tuicallkit-kt、:atomic_x 与 projectDir 映射" if settings_ok
                         else "settings 缺少 :tuicallkit-kt / :atomic_x 的 include，或 :tuicallkit-kt 没有映射到 call/tuicallkit-kt"))
    dirs_ok = all(find_build_file(root / d) is not None for d in (ATOMIC_X_DIR, TUICALLKIT_DIR))
    checks.append(_check("source_modules_present", dirs_ok,
                         "atomic_x 与 call/tuicallkit-kt 的 build.gradle 都存在" if dirs_ok
                         else "atomic_x 或 call/tuicallkit-kt 目录缺失（或没有 build.gradle）：官方源码还没导入"))
    usersig_ok = (root / DEBUG_USERSIG_REL).is_file()
    checks.append(_check("debug_usersig_file", usersig_ok,
                         "tuicallkit-kt 里有 GenerateTestUserSig.kt" if usersig_ok
                         else "tuicallkit-kt 里缺少 GenerateTestUserSig.kt（本地调试登录要用）"))

    # --- 根插件
    if prof["root_plugin_style"] == "buildscript":
        checks.append(_check("root_plugins", False,
                             "根构建文件用 buildscript { classpath } 声明插件，无法判断是否有 Library 与 Kotlin 插件，请用户自查",
                             level="warn"))
    else:
        plug_ok = ex["root_has_kotlin_plugin"] and ex["root_has_library_plugin"]
        checks.append(_check("root_plugins", plug_ok,
                             "根 plugins {} 里有 com.android.library 与 org.jetbrains.kotlin.android" if plug_ok
                             else "根 plugins {} 缺少 com.android.library 或 org.jetbrains.kotlin.android"))

    # --- app 依赖
    checks.append(_check("app_depends_tuicallkit", ex["app_depends_tuicallkit"],
                         "app 依赖 :tuicallkit-kt" if ex["app_depends_tuicallkit"] else "app 缺少对 :tuicallkit-kt 的依赖"))
    checks.append(_check("app_depends_atomic_x", ex["app_depends_atomic_x"],
                         "app 依赖 :atomic_x" if ex["app_depends_atomic_x"]
                         else "app 缺少本版本双模块配置中的 :atomic_x 直接依赖，请按 app-dependency snippet 核对"))

    # --- gradle.properties
    checks.append(_check("use_androidx", ex["use_androidx"] == "true",
                         "android.useAndroidX=true" if ex["use_androidx"] == "true"
                         else f"gradle.properties 里 android.useAndroidX 是 {ex['use_androidx']}，需要为 true"))
    overridden = ex["atomicx_core_sdk_overridden"]
    sdk_ok = overridden or ex["atomicx_core_defaults_consistent"]
    checks.append(_check("atomicx_core_sdk_set", sdk_ok,
                         ("已设置 atomicxCoreSdk" if overridden else "两个源码模块的 atomicx-core 默认版本已一致，无需额外覆盖") if sdk_ok
                         else "两个模块的 atomicx-core 默认版本不一致或无法确认，需要核对并统一；基线中未统一曾导致 ContextProvider 编译失败"))
    if overridden:
        mine = ATOMICX_RE.search(properties_value(gp_text, "atomicxCoreSdk") or "")
        default = _module_atomicx_default(root)
        if mine and default:
            same = mine.group(1) == default
            checks.append(_check("atomicx_core_sdk_consistent", same,
                                 f"atomicxCoreSdk 与 tuicallkit-kt 默认版本一致（{default}）" if same
                                 else f"atomicxCoreSdk 是 {mine.group(1)}，tuicallkit-kt 默认是 {default}：不同的版本没有验证过，请确认",
                                 level="warn"))
        else:
            checks.append(_check("atomicx_core_sdk_consistent", False,
                                 "无法比对 atomicxCoreSdk 与 tuicallkit-kt 默认版本（不在 gradle.properties 里，或读不到版本），请用户自查",
                                 level="warn"))

    # --- Manifest / 混淆
    theme = prof["call_theme"]
    checks.append(_check("call_activity_theme", theme["status"] == "compatible",
                         "通话 Activity 的静态主题继承链兼容 AppCompat；仍需构建及启动页面验证" if theme["status"] == "compatible"
                         else ("通话 Activity 继承了不兼容 AppCompat 的主题，需要按已确认的清单修复"
                               if theme["status"] == "incompatible" else
                               "通话 Activity 的主题无法静态确认，请检查实际变体的合并 Manifest / 资源并启动页面验证"),
                         level="error" if theme["status"] == "incompatible" else "warn"))
    manifest_ok = ex["manifest_has_tools_ns"] and ex["manifest_replace_allow_backup"]
    checks.append(_check("manifest_replace_allow_backup", manifest_ok,
                         "Manifest 有 xmlns:tools 与 tools:replace 含 android:allowBackup" if manifest_ok
                         else "Manifest 缺少 xmlns:tools，或 tools:replace 没有包含 android:allowBackup（imsdk 的 allowBackup 会冲突）"))
    checks.append(_check("proguard_keep_tencent", ex["proguard_keep_tencent"],
                         "proguard-rules.pro 含 -keep class com.tencent.**{*;}" if ex["proguard_keep_tencent"]
                         else "proguard-rules.pro 缺少 -keep class com.tencent.**{*;}"))

    # --- BuildConfig 与凭证隔离
    enabled = bool(re.search(r"buildConfig\s*=?\s*true\b", app_code))
    checks.append(_check("build_config_enabled", enabled,
                         "buildFeatures 打开了 buildConfig" if enabled
                         else "没有打开 buildFeatures.buildConfig（AGP 8 起默认不生成 BuildConfig）"))
    fields = analyze_secret_fields(app_code)
    injected = ex["build_config_injected"] and fields["has_debug"]
    checks.append(_check("build_config_injected", injected,
                         "debug 的 BuildConfig 注入了 SDK_APP_ID 与 SECRET_KEY" if injected
                         else "app 构建文件里没有在 debug 块内注入 SDK_APP_ID / SECRET_KEY"))
    release_ok = fields["leaks"] == 0 and (fields["count"] == 0 or fields["has_release_empty"])
    checks.append(_check("secret_not_in_release_config", release_ok,
                         "SECRET_KEY 只在 debug 块里注入，release 里是空串" if release_ok
                         else "SECRET_KEY 在 debug 块之外被赋了非空值，或 release 块里没有把它设为空串：release 包可能带入 SecretKey"))

    # --- local.properties（只看键、sdkAppId 值、secretKey 是否非空）
    lp = root / "local.properties"
    lp_text = read_text(lp) if lp.is_file() else ""
    has_sdk = properties_has_key(lp_text, "call.sdkAppId")
    checks.append(_check("local_properties_sdkappid_key", has_sdk,
                         "local.properties 含 call.sdkAppId" if has_sdk else "local.properties 缺少 call.sdkAppId"))
    if has_sdk and sdkappid is not None:
        raw = (properties_value(lp_text, "call.sdkAppId") or "").strip().strip("\"' ")
        same = raw == str(sdkappid)
        checks.append(_check("local_properties_sdkappid_value", same,
                             "call.sdkAppId 与已确认的 SDKAppID 一致" if same
                             else f"call.sdkAppId 与已确认的 SDKAppID（{sdkappid}）不一致，请用户核对"))
    has_secret = properties_has_key(lp_text, "call.secretKey")
    checks.append(_check("local_properties_secretkey_key", has_secret,
                         "local.properties 含 call.secretKey 这一行" if has_secret
                         else "local.properties 缺少 call.secretKey= 这一行，用户不知道往哪填"))
    filled = bool((properties_value(lp_text, "call.secretKey") or "").strip().strip("\"' "))
    checks.append(_check("secret_key_filled", filled,
                         "call.secretKey 已填写（内容未输出）" if filled
                         else "call.secretKey 还是空的，运行前你需要自己在 local.properties 里填写，并重新构建", level="warn"))
    del lp_text

    # --- git 与泄漏
    checks.append(_check("gitignore_local_properties", ex["gitignore_has_local_properties"],
                         ".gitignore 已忽略 local.properties" if ex["gitignore_has_local_properties"]
                         else ".gitignore 没有忽略 local.properties，SecretKey 可能被提交"))
    tracked = _git_ls_files(root, "local.properties")
    if tracked is not None:
        checks.append(_check("local_properties_not_tracked", not tracked,
                             "local.properties 未被 git 跟踪" if not tracked
                             else "local.properties 已被 git 跟踪：需要 git rm --cached，并到控制台重置 SecretKey"))
    leaks = scan_secret_literals(root)
    checks.append(_check("no_secret_literal_in_source", not leaks,
                         "没有发现疑似 SecretKey 的字面量" if not leaks
                         else "以下位置疑似写了 SecretKey 字面量（内容未显示）：" + ", ".join(leaks[:10])))

    # --- SDK 版本与构建状态
    ms, cs = prof["min_sdk"], prof["compile_sdk"]
    checks.append(_check("app_min_sdk", ms is not None and ms >= MIN_SDK_REQUIRED,
                         f"minSdk {ms}" if ms is not None and ms >= MIN_SDK_REQUIRED
                         else (f"minSdk 是 {ms}，需要 {MIN_SDK_REQUIRED} 及以上" if ms is not None
                               else "读不到 minSdk（可能来自变量或版本目录），请用户自查需 ≥ 21"),
                         level="error" if ms is not None else "warn"))
    checks.append(_check("app_compile_sdk", cs is not None and cs >= COMPILE_SDK_RECOMMENDED,
                         f"compileSdk {cs}" if cs is not None and cs >= COMPILE_SDK_RECOMMENDED
                         else (f"compileSdk 是 {cs}，低于 {COMPILE_SDK_RECOMMENDED}，没有验证过" if cs is not None
                               else "读不到 compileSdk，请用户自查"), level="warn"))
    built = (root / ".gradle").is_dir() or (app_dir / "build").is_dir()
    checks.append(_check("dependencies_synced", built,
                         "工程已经构建过" if built else "还没有构建过：请在 Android Studio 里 Sync 并构建一次，再检查依赖冲突",
                         level="warn"))
    return _summarize(checks, {"media_type": media_type})


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--project-root", type=Path, required=True)
    p.add_argument("--app-module", help="应用模块目录名；省略时取探测到的第一个")
    p.add_argument("--sdkappid", type=int)
    p.add_argument("--media-type", choices=["audio", "video", "both"], default="both")
    return p


def main() -> int:
    a = _build_parser().parse_args()
    result = verify(a.project_root, a.app_module, a.sdkappid, a.media_type)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
