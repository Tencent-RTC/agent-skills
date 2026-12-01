---
source_repo: Tencent-RTC/TUIKit_Android
baseline_commit: f8cba855b7ec5f5c535006f68b0b42feb996cb62
source_file: skill-authored (官方快速接入文档的 include 写法 + 目录映射)
source_anchor: "include(\":tuicallkit-kt\")"
sdk_version: atomicx-core 5.3.2.0 / tuicore 8.8.7357
verified_at: 2026-11-23
verified: built (debug + release) on f8cba855 in a Kotlin DSL + Kotlin project; Gradle 8.7 / AGP 8.6.0 / Kotlin 1.9.22 / JDK 17
---

Kotlin DSL 的 `settings.gradle.kts`。把下面三段追加到文件末尾（已有同名 `include` 就跳过，不要重复）。

目录约定：`atomic_x` 和 `call/tuicallkit-kt` 都复制到**工程根目录**（与 `app` 同级），所以 `tuicallkit-kt` 要映射到 `call/tuicallkit-kt`。

```kotlin
include(":tuicallkit-kt")
include(":atomic_x")
project(":tuicallkit-kt").projectDir = file("call/tuicallkit-kt")
```

两个模块的第三方依赖来自 `google()` 和 `mavenCentral()`。工程的 `dependencyResolutionManagement.repositories`（或各模块的 `repositories`）里必须有这两个仓库；缺哪个就在已有的 `repositories {}` 里补哪个，不要新建第二个块。
