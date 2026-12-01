---
source_repo: Tencent-RTC/TUIKit_Android
baseline_commit: f8cba855b7ec5f5c535006f68b0b42feb996cb62
source_file: skill-authored (本地调试凭证注入)
source_anchor: "buildConfigField(\"String\", \"SECRET_KEY\""
sdk_version: atomicx-core 5.3.2.0 / tuicore 8.8.7357
verified_at: 2026-11-23
verified: built (debug + release) on f8cba855 in a Kotlin DSL + Kotlin project; SecretKey found 1x in debug dex, 0x in release dex; Gradle 8.7 / AGP 8.6.0 / Kotlin 1.9.22 / JDK 17
---

本地调试凭证只注入 **debug** 构建；release 构建里 `SDK_APP_ID` 是 `0`、`SECRET_KEY` 是空串，release 包不含 SecretKey。凭证值来自根目录 `local.properties`（默认不进 git）。

分两处改 `app/build.gradle.kts`。**已有同名内容就跳过；已有 `buildTypes` / `debug` / `release` 块时把里面的行并入，不要新建第二个同名块。**

**① 文件最顶部**（`plugins {}` 之前）加 import；`plugins {}` 之后加读取逻辑：

```kotlin
import java.util.Properties
```

```kotlin
val localProps = Properties().apply {
    val f = rootProject.file("local.properties")
    if (f.exists()) f.inputStream().use { load(it) }
}

// 去掉首尾空格和引号：SecretKey 被引号包住时，引号会被当成密钥内容，导致 70009 UserSig 校验失败
fun quoted(key: String): String =
    "\"" + (localProps.getProperty(key) ?: "").trim().trim('"', '\'', ' ')
        .replace("\\", "\\\\").replace("\"", "\\\"") + "\""
```

**② `android {}` 块内**：

```kotlin
buildFeatures {
    buildConfig = true
}

buildTypes {
    // 调试凭证只注入 debug：release 的 BuildConfig 里这两项一律是空值
    debug {
        val sdkAppId = (localProps.getProperty("call.sdkAppId") ?: "").trim().ifEmpty { "0" }
        buildConfigField("int", "SDK_APP_ID", sdkAppId)
        buildConfigField("String", "SECRET_KEY", quoted("call.secretKey"))
    }
    release {
        buildConfigField("int", "SDK_APP_ID", "0")
        buildConfigField("String", "SECRET_KEY", "\"\"")
    }
}
```

`buildFeatures { buildConfig = true }`：AGP 8.0 起 `BuildConfig` 默认不再生成，必须显式打开；已有该设置就不重复。AGP 7 及以下没有这个开关（默认就生成），本 snippet 只在 AGP 8.6.0 上验证过。
