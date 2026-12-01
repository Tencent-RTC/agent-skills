---
source_repo: Tencent-RTC/TUIKit_Android
baseline_commit: f8cba855b7ec5f5c535006f68b0b42feb996cb62
source_file: skill-authored (两个源码模块都声明了 org.jetbrains.kotlin.android 插件，宿主根工程必须能解析它)
source_anchor: "id 'org.jetbrains.kotlin.android'"
sdk_version: atomicx-core 5.3.2.0 / tuicore 8.8.7357
verified_at: 2026-11-23
verified: built (debug + release) on f8cba855 in a Groovy DSL + Java project; Gradle 8.7 / AGP 8.6.0 / Kotlin 1.9.22 / JDK 17; other versions not verified
---

根目录 `build.gradle` 的 `plugins {}` 里需要有 `com.android.library` 和 `org.jetbrains.kotlin.android`（两个源码模块是 Android Library 且用 Kotlin 写）。即使宿主 App 是纯 Java 也一样。

**只补缺的行；已有的行（含它的版本号）原样保留，不要改版本。**

```groovy
plugins {
    id 'com.android.library' version '8.6.0' apply false
    id 'org.jetbrains.kotlin.android' version '1.9.22' apply false
}
```

上面的版本号只是「验证过能构建」的组合。宿主已经有 AGP / Kotlin 版本时，沿用宿主的，不要为了本接入升降级；兼容性以构建结果为准（未做过其它版本的兼容性验证）。

只支持根 `build.gradle` 用 `plugins {}` 块声明插件的工程。老式 `buildscript { dependencies { classpath ... } }` 写法没有验证过，遇到时不要自动改，指给用户官方文档。
