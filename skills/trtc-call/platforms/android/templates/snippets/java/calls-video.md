---
source_repo: Tencent-RTC/TUIKit_Android
baseline_commit: f8cba855b7ec5f5c535006f68b0b42feb996cb62
source_file: call/tuicallkit-kt/src/main/java/com/tencent/qcloud/tuikit/tuicallkit/TUICallKit.kt
source_anchor: "open fun calls("
sdk_version: atomicx-core 5.3.2.0 / tuicore 8.8.7357
verified_at: 2026-11-23
verified: compiled on f8cba855 (Groovy DSL + Java); the only difference from calls-audio is CallMediaType.Video; a video call was never made
---

```java
// 必须由用户点击触发（通话按钮 / 联系人条目点击）。
// calleeUserId 换成被叫的 userID；1v1 传单元素列表，群呼传多个。
List<String> userIdList = new ArrayList<>();
userIdList.add(calleeUserId);
TUICallKit.createInstance(context).calls(userIdList, CallMediaType.Video, new CallParams(), new CompletionHandler() {
    @Override
    public void onSuccess() {}

    @Override
    public void onFailure(int code, String desc) {
        // -1002：返回的描述是「套餐不含 Basic Call 能力」。先到控制台核对套餐；核对后仍报错，原因未明，见 integration-reference.md。
        // 6017：被叫 userID 在该 SDKAppID 下不存在或从未登录过。
    }
});
```
