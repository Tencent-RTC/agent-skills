---
source_repo: Tencent-RTC/TUIKit_Android
baseline_commit: f8cba855b7ec5f5c535006f68b0b42feb996cb62
source_file: skill-authored (官方快速接入文档的 Manifest 要求)
source_anchor: "tools:replace=\"android:allowBackup\""
sdk_version: atomicx-core 5.3.2.0 / tuicore 8.8.7357
verified_at: 2026-11-23
verified: built (debug + release) on f8cba855 and merged manifest read with android:allowBackup="false"; Gradle 8.7 / AGP 8.6.0 / Kotlin 1.9.22 / JDK 17
---

改 `app/src/main/AndroidManifest.xml`。依赖里的 `imsdk-plus` 自己声明了 `android:allowBackup`，不加 `tools:replace` 时可能与宿主声明冲突，官方文档要求加上。

1. `<manifest>` 根节点上没有 `xmlns:tools` 就加上：

```xml
xmlns:tools="http://schemas.android.com/tools"
```

2. `<application>` 节点上加 `tools:replace`：

```xml
tools:replace="android:allowBackup"
```

3. `<application>` 上**没有** `android:allowBackup` 时，再加（官方文档的写法）：

```xml
android:allowBackup="false"
```

规则：
- `<application>` 已有 `android:allowBackup` 时保持用户原值不动，只加 `tools:replace`。
- 已有 `tools:replace` 时把 `android:allowBackup` 并进逗号分隔的列表，如 `tools:replace="android:theme,android:allowBackup"`，不要写成两个同名属性。
- 已含 `android:allowBackup` 的 `tools:replace` 就跳过。

**不需要手写 `RECORD_AUDIO`、`CAMERA`、`INTERNET` 等权限**：库自己的 Manifest 会通过 Manifest Merger 合并进宿主。基线版本的完整运行时授权流程尚未验证，实际提示与验证边界见 `playbooks/integration-reference.md`，不要将权限声明合并等同于运行时授权通过。
