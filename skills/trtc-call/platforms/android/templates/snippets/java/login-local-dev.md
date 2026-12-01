---
source_repo: Tencent-RTC/TUIKit_Android
baseline_commit: f8cba855b7ec5f5c535006f68b0b42feb996cb62
source_file: application/app/src/main/java/com/tencent/uikit/app/login/LoginActivity.kt (登录入口；本地签名副本见 playbooks/integration-reference.md)
source_anchor: "LoginStore.shared.login(Context, int, String, String, CompletionHandler)"
sdk_version: atomicx-core 5.3.2.0 / tuicore 8.8.7357
verified_at: 2026-11-25
verified: compiled on upstream 1a8dbaf9 in KTS and Groovy hosts (debug + release + duplicate-class check); source/API baseline f8cba855; Java device login not yet verified
---

需要 `import <你应用的 namespace>.BuildConfig;`（与宿主代码不在同一个包时）。`context` 换成宿主的 `Context`，`userId` 换成当前登录的业务用户 ID。`GenerateTestUserSig.genTestUserSig` 与 `TUICallKit.createInstance` 都带 `@JvmStatic`，Java 里直接静态调用，不要写 `.INSTANCE` 或 `.Companion`。`LoginStore.shared` 是公开静态字段，直接用 `LoginStore.shared.login(...)`。

```java
// 主叫与被叫都先初始化来电界面监听；不要等到用户第一次发起呼叫才创建。
TUICallKit.createInstance(context);
// 仅本地联调：用导入时放进 tuicallkit-kt 的 GenerateTestUserSig 在客户端签发 UserSig。
// SDK_APP_ID / SECRET_KEY 来自 BuildConfig：debug 构建里有值，release 构建里是 0 和空串。
// SecretKey 由你自己写进 local.properties。上线前必须改为向你的业务后端请求 userSig，并删除这段代码。
final int sdkAppId = BuildConfig.SDK_APP_ID;
String userSig = GenerateTestUserSig.genTestUserSig(userId, sdkAppId, BuildConfig.SECRET_KEY);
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
