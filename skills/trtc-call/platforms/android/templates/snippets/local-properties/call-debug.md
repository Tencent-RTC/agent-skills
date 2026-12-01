---
source_repo: Tencent-RTC/TUIKit_Android
baseline_commit: f8cba855b7ec5f5c535006f68b0b42feb996cb62
source_file: skill-authored (本地调试凭证文件)
source_anchor: "call.sdkAppId"
sdk_version: atomicx-core 5.3.2.0 / tuicore 8.8.7357
verified_at: 2026-11-23
verified: used by the debug build of both projects built on f8cba855 (read via rootProject.file("local.properties"))
---

追加到工程根目录的 `local.properties`（Android Studio 自动生成的那个文件，里面已有 `sdk.dir`，**不要覆盖已有内容**，只追加）。文件不存在就新建。

写入前只用「某个键是否已存在」的方式检查，**不要读取该文件的内容**：用户可能已经填了 SecretKey。

追加内容（`<SDKAppID>` 换成 session 里的 SDKAppID；占位流程里写 `0`）：

```properties
# TRTC Call 本地调试凭证：只在 debug 构建生效，不要提交、不要发给别人
call.sdkAppId=<SDKAppID>
call.secretKey=
```

`call.secretKey=` 后面**保持为空**，由用户自己在 Android Studio 里填入控制台里的 SecretKey。写成 `call.secretKey=abc...` 即可，**不要加引号**（带引号的值构建脚本会自动去掉，但不要依赖它）。

填好后需要重新构建；`BuildConfig` 在编译期写入，只重装旧的 APK 不会生效。
