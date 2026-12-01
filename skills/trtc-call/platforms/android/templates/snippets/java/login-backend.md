---
source_repo: Tencent-RTC/TUIKit_Android
baseline_commit: f8cba855b7ec5f5c535006f68b0b42feb996cb62
source_file: application/app/src/main/java/com/tencent/uikit/app/login/LoginActivity.kt (登录入口；本地签名副本见 playbooks/integration-reference.md)
source_anchor: "LoginStore.shared.login(Context, int, String, String, CompletionHandler)"
sdk_version: atomicx-core 5.3.2.0 / tuicore 8.8.7357
verified_at: 2026-11-25
verified: compiled on upstream 1a8dbaf9 in KTS and Groovy hosts (debug + release + duplicate-class check); source/API baseline f8cba855; backend UserSig service integration and Java device login not verified
---

`sdkAppId`、`userId`、`userSig` 都是你后端返回的值，客户端不得持有 SecretKey。

```java
// 主叫与被叫都需要初始化来电界面监听。
TUICallKit.createInstance(context);
LoginStore.shared.login(context, sdkAppId, userId, userSig, new CompletionHandler() {
    @Override
    public void onSuccess() {
        // 登录成功。呼叫请由用户点击触发。
    }

    @Override
    public void onFailure(int code, String desc) {
        // 登录失败：向用户展示错误码，呼叫入口保持禁用。
    }
});
```
