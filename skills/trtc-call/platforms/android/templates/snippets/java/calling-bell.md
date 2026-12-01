---
source_repo: Tencent-RTC/TUIKit_Android
baseline_commit: f8cba855b7ec5f5c535006f68b0b42feb996cb62
source_file: call/tuicallkit-kt/src/main/java/com/tencent/qcloud/tuikit/tuicallkit/TUICallKit.kt
source_anchor: "open fun setCallingBell(filePath: String?)"
sdk_version: atomicx-core 5.3.2.0 / tuicore 8.8.7357
verified_at: 2026-11-29
verified: source/API checked; setting and reset snippets compiled on f8cba855 in Kotlin and Java hosts (debug + release + duplicate-class check); audible playback pending
---

`context` 与 `ringtoneFile` 必须取自目标位置已有的 Context 和 `java.io.File`。
音频资源变成实际 File 的准备步骤见 `playbooks/custom-ringtone.md`，不能把资源名或电脑路径代入。

设置铃声（File 缺失或不可读时不改变现有设置；仍需试听编码与音量）：

```java
if (ringtoneFile.isFile() && ringtoneFile.canRead()) {
    TUICallKit.createInstance(context).setCallingBell(ringtoneFile.getAbsolutePath());
} else {
    android.util.Log.w("TRTCCall", "Custom ringtone file is missing or unreadable");
}
```

用户明确要求恢复默认时：

```java
TUICallKit.createInstance(context).setCallingBell(null);
```
