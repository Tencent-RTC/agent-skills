---
source_repo: Tencent-RTC/TUIKit_Android
baseline_commit: 201ac74604b60e93db0f19cc360fe3df4a5f6f57
source_file: call/tuicallkit-kt/src/main/java/com/tencent/qcloud/tuikit/tuicallkit/call/callview/CallActivity.kt
source_anchor: "internal class CallActivity : AppCompatActivity()"
sdk_version: atomicx-core 5.3.2.0 / tuicore 8.8.7357
verified_at: 2026-11-29
verified: source requirement confirmed; Kotlin/Java x KTS/Groovy debug/release and duplicate-class builds passed on f8cba855; merged manifests preserve host theme and set only CallActivity theme; activity-only runtime acceptance pending
---

`CallActivity` 继承 `AppCompatActivity`，需要 AppCompat 或其派生主题。
官方依据：https://developer.android.com/reference/androidx/appcompat/app/AppCompatActivity

仅在需要修复且用户已确认时，在宿主 Manifest 的 `<application>` 内合并下面的 Activity 声明。
这是给库已有页面配置主题，不新增 Activity 源码，不修改库文件、宿主 Application 或其它页面的主题。

```xml
<activity
    android:name="com.tencent.qcloud.tuikit.tuicallkit.call.callview.CallActivity"
    android:theme="@style/Theme.AppCompat.Light.NoActionBar" />
```

已有该 Activity 节点时只合并主题属性，不能重复声明。已有兼容主题时保留用户原配置。
宿主自定义主题需检查 `parent`（含夜间等资源变体），不能仅凭名字含 Material 或 AppCompat 判定兼容。
无法确认、存在 Manifest 占位符或变体覆盖时，说明限制并核对实际合并产物，不强行替换主题。
若上游已显式配置主题而产生合并冲突，先展示冲突并确认，不自动添加宽泛的 `tools:replace`。
落地后须构建、核对合并后的 CallActivity 主题，并由测试者实际打开通话页面；编译通过不代表运行验证通过。
