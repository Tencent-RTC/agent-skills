---
source_repo: Tencent-RTC/TUIKit_Android
baseline_commit: f8cba855b7ec5f5c535006f68b0b42feb996cb62
source_file: skill-authored (AndroidX 依赖要求) + call/tuicallkit-kt/build.gradle 与 atomic_x/build.gradle 里 atomicxCoreSdk 覆盖键的读取方式
source_anchor: "rootProject.getProperties().containsKey(\"atomicxCoreSdk\")"
sdk_version: atomicx-core 5.3.2.0 / tuicore 8.8.7357
verified_at: 2026-11-23
verified: built (debug + release) on f8cba855 in a Kotlin DSL + Kotlin project and a Groovy DSL + Java project; Gradle 8.7 / AGP 8.6.0 / Kotlin 1.9.22 / JDK 17. Without the atomicxCoreSdk line the Kotlin project failed to compile (atomic_x: Unresolved reference ContextProvider)
---

先核对根目录 `gradle.properties` 和两个源码模块的默认依赖。已有配置保持不动；默认版本已一致时，不需要额外写 `atomicxCoreSdk`。

**1. AndroidX**：两个源码模块依赖 AndroidX（appcompat、recyclerview、constraintlayout 等）。已有 `android.useAndroidX=true` 就跳过；已有且值是 `false` 时**不要改**，告知用户（改它会影响整个工程）。

**2. 统一 `atomicx-core` 版本**：`atomic_x` 与 `tuicallkit-kt` 各自写了一个 `atomicx-core` 默认版本，在 `f8cba855` 上两者不一致（`atomic_x` 是 `4.3.0.25`，`tuicallkit-kt` 是 `5.3.2.0`）。两个模块都先读 `rootProject` 的 `atomicxCoreSdk` 属性，有就用它。不加这一项时，`atomic_x` 会解析到 `4.3.0.25`，缺少它自己源码用到的类，**编译失败**（`Unresolved reference: ContextProvider`）。

`<版本>` 取导入后 `call/tuicallkit-kt/build.gradle` 里 `io.trtc.uikit:atomicx-core:` 后面的版本号（`f8cba855` 上是 `5.3.2.0`）；**读不到或有多个不同值就停下问用户，不要猜**。

下面是需要补齐时的配置文本；只追加缺失的 AndroidX 设置，以及默认版本不一致时才需要的覆盖行，不要整块无条件追加。

```properties
android.useAndroidX=true

# 统一两个 TUICallKit 源码模块使用的 atomicx-core 版本
atomicxCoreSdk=io.trtc.uikit:atomicx-core:<版本>
```

用户工程已经有 `atomicxCoreSdk`（比如自己统一过依赖版本）时不改，告知「这个版本由你决定，必须与 `call/tuicallkit-kt/build.gradle` 里的版本一致或更高」——「更高」没有验证过，只能说是推断。
