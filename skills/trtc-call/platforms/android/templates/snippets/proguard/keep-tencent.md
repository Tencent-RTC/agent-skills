---
source_repo: Tencent-RTC/TUIKit_Android
baseline_commit: f8cba855b7ec5f5c535006f68b0b42feb996cb62
source_file: skill-authored (官方快速接入文档的混淆要求)
source_anchor: "-keep class com.tencent.**{*;}"
sdk_version: atomicx-core 5.3.2.0 / tuicore 8.8.7357
verified_at: 2026-11-23
verified: file content only; release was built with minifyEnabled false, so R8 shrinking with this rule was never run
---

加到 `app/proguard-rules.pro`（已有同一行就跳过；文件不存在就新建，并确认 `release` 的 `proguardFiles` 引用了它）。SDK 内部使用 Java 反射，开启混淆时必须保留。

```
-keep class com.tencent.**{*;}
```

只有 `release` 开启了 `minifyEnabled` / `isMinifyEnabled` 时它才起作用。验证过的构建没有开混淆，所以**开混淆后的运行结果没有验证过**。
