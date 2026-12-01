---
source_repo: Tencent-RTC/TUIKit_Android
baseline_commit: f8cba855b7ec5f5c535006f68b0b42feb996cb62
source_file: application/app/src/main/java/com/tencent/uikit/app/login/LoginActivity.kt + call/tuicallkit-kt/src/main/java/com/tencent/qcloud/tuikit/tuicallkit/TUICallKit.kt
source_anchor: "import io.trtc.tuikit.atomicxcore.api.CompletionHandler"
sdk_version: atomicx-core 5.3.2.0 / tuicore 8.8.7357
verified_at: 2026-11-25
verified: compiled on upstream 1a8dbaf9 in KTS and Groovy hosts (debug + release + duplicate-class check); source/API baseline f8cba855
---

```java
import io.trtc.tuikit.atomicxcore.api.login.LoginStore;
import com.tencent.qcloud.tuikit.tuicallkit.TUICallKit;
import com.tencent.qcloud.tuikit.tuicallkit.debug.GenerateTestUserSig;

import java.util.ArrayList;
import java.util.List;

import io.trtc.tuikit.atomicxcore.api.CompletionHandler;
import io.trtc.tuikit.atomicxcore.api.call.CallMediaType;
import io.trtc.tuikit.atomicxcore.api.call.CallParams;
```
