---
source_repo: Tencent-RTC/TUIKit_Android
baseline_commit: f8cba855b7ec5f5c535006f68b0b42feb996cb62
source_file: skill-authored (官方快速接入文档的 app 依赖写法)
source_anchor: "api(project(\":tuicallkit-kt\"))"
sdk_version: atomicx-core 5.3.2.0 / tuicore 8.8.7357
verified_at: 2026-11-23
verified: built (debug + release) on f8cba855 in a Kotlin DSL + Kotlin project; Gradle 8.7 / AGP 8.6.0 / Kotlin 1.9.22 / JDK 17
---

把下面两行加到 App 模块 `app/build.gradle.kts` 的 `dependencies {}` 里（已有的行就跳过）。第一行与官方文档一致用 `api`。

```kotlin
api(project(":tuicallkit-kt"))
implementation(project(":atomic_x"))
```

这里沿用本版本已构建验证的双模块依赖配置。已有依赖不重复添加，也不删除用户原有依赖。登录使用 `LoginStore.shared.login`；不要为了兼容旧 `TUILogin` 而另加或替换 SDK。

构建要求（来自两个源码模块自身的 `build.gradle`，不由本 snippet 设置）：两个模块的 `minSdk` 是 21；`atomic_x` 的 `compileSdk` 是 34，`tuicallkit-kt` 的是 35。验证过宿主 `compileSdk 34` 能构建，所以宿主不必升到 35。两个模块固定按 Java 17 编译，运行 Gradle 的 JDK 要 17 及以上。App 的 `minSdk` 低于 21 会在构建时因为 Manifest 合并失败；宿主 `compileSdk` 低于 34 没有验证过。App 自己的 `minSdk` / `compileSdk` 不自动改，告知用户。