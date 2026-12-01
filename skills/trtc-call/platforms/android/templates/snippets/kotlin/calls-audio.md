---
source_repo: Tencent-RTC/TUIKit_Android
baseline_commit: f8cba855b7ec5f5c535006f68b0b42feb996cb62
source_file: call/tuicallkit-kt/src/main/java/com/tencent/qcloud/tuikit/tuicallkit/TUICallKit.kt
source_anchor: "open fun calls("
sdk_version: atomicx-core 5.3.2.0 / tuicore 8.8.7357
verified_at: 2026-11-23
verified: compiled on f8cba855 (Kotlin DSL + Kotlin); the call itself is NOT verified on f8cba855: calls() returned -1002 (package does not support Basic Call ability), cause unconfirmed; the same SDKAppID on atomicx-core 4.3.0.25 returned calls success
---

官方文档 50991 的 1v1 Kotlin 示例声明的是 `callParams` 却传 `params`，照抄编译不过；本 snippet 以编译通过的写法为准。

```kotlin
// 必须由用户点击触发（通话按钮 / 联系人条目点击）。
// calleeUserId 换成被叫的 userID；1v1 传单元素列表，群呼传多个。
val userIdList = mutableListOf(calleeUserId)
TUICallKit.createInstance(context).calls(
    userIdList, CallMediaType.Audio, CallParams(),
    object : CompletionHandler {
        override fun onSuccess() {}

        override fun onFailure(code: Int, desc: String) {
            // -1002：返回的描述是「套餐不含 Basic Call 能力」。先到控制台核对套餐；核对后仍报错，原因未明，见 integration-reference.md。
            // 6017：被叫 userID 在该 SDKAppID 下不存在或从未登录过。
        }
    }
)
```
