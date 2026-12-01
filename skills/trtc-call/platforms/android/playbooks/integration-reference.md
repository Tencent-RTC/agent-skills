# version-notes: TUICallKit Android 源码模块 (atomicx-core 5.3.2.0 / tuicore 8.8.7357)

> Android 原生（Kotlin / Java，View 体系）Call 集成的事实单一来源。事实来自两处：官方 `TUIKit_Android`
> 仓库在基线提交 `f8cba855b7ec5f5c535006f68b0b42feb996cb62` 上的源码（见各 snippet frontmatter 的 `baseline_commit`），
> 以及在验证工程里（Kotlin DSL + Kotlin、Groovy DSL + Java 各一个）的构建结果。证据记录在仓库外的维护笔记里。
> 标注「未验证」的内容不得写进面向用户的代码或承诺。

## 版本与分发

- **只有源码拷贝，没有 Maven 坐标**：`call/tuicallkit-kt` 没有发布配置。接入方式是把官方仓库
  `Tencent-RTC/TUIKit_Android` 里的 `atomic_x` 和 `call/tuicallkit-kt` 两个目录复制进用户工程根目录，再改 Gradle。
- 仓库地址：`https://github.com/Tencent-RTC/TUIKit_Android.git`；GitHub 无法访问时用
  `https://cnb.cool/tencent/cloud/trtc/TUIKit_Android`（这个镜像地址来自本仓库的 Chat Android skill，本 skill 没有单独验证过它）。
- 克隆的是**默认分支最新提交**，不固定 commit。snippet 的 `baseline_commit` 是「验证时的提交」，导入前要做基线校验（见下）。
- 基线提交上，依赖解析为 `atomicx-core 5.3.2.0`、`tuicore 8.8.7357`；没有 `rtc_room_engine` 和 `common`。
- **两个模块默认的 `atomicx-core` 版本不一致**：`atomic_x` 默认 `4.3.0.25`，`tuicallkit-kt` 默认 `5.3.2.0`。两个模块都读 `rootProject`
  的 `atomicxCoreSdk` 属性。**必须在 `gradle.properties` 里设 `atomicxCoreSdk=io.trtc.uikit:atomicx-core:<版本>`（取 `tuicallkit-kt` 的默认版本）**；
  不设则 `atomic_x` 编译失败（`Unresolved reference: ContextProvider`，已验证）。
- 上述不一致仅指验证基线。导入的新提交若两模块默认版本已经相同，无需额外设置 `atomicxCoreSdk`；probe/verify 会核对，不能因为缺少这个覆盖键就把已一致的工程判为失败。
- 构建环境验证过的组合：Gradle 8.7、AGP 8.6.0、Kotlin 1.9.22。`atomic_x` 的 `compileSdk` 是 34，`tuicallkit-kt` 是 35；宿主 `compileSdk 34` 能构建（已验证）。两个模块 `minSdk` 21。其它组合没有验证。
- Gradle 主版本 ≥ 8 时，两个模块固定按 Java 17 编译，运行 Gradle 的 JDK 需要 17 及以上。

### 基线校验（克隆之后、复制之前）

1. 读克隆目录的 `git rev-parse HEAD`，与 snippet frontmatter 的 `baseline_commit` 比较。
2. 相同：继续。
3. 不同：在克隆目录里 grep 下列关键签名，**全部存在才继续**，缺任何一个就停下告知用户，不凭记忆硬写：
   - `call/tuicallkit-kt/src/main/java/com/tencent/qcloud/tuikit/tuicallkit/TUICallKit.kt` 含 `fun createInstance(` 和 `open fun calls(`
   - 同一个文件里 `calls` 的参数含 `CallMediaType` 和 `CallParams`
   - `atomic_x/build.gradle` 与 `call/tuicallkit-kt/build.gradle` 存在
   - 两个 `build.gradle` 里都能读到 `atomicxCoreSdk` 的默认版本；读不到，或读到的 `tuicallkit-kt` 默认版本无法确定，就停下问用户，不猜
4. **比对两个模块默认的 `atomicx-core` 版本**：不一致是正常的（见上），但要把 `tuicallkit-kt` 的版本写进 `gradle.properties`。若发现两个模块已经一致，或出现第三种写法，如实告知，不套用本文的结论。
5. 把实际克隆到的提交写进 session（`android_import_commit`），排障时用。
6. 提交不同、签名都在时，如实告知「你拿到的不是我验证过的版本，我只核对了关键方法还在」，**这个组合没有构建验证过**。
7. **不检查**官方仓库里的 `GenerateTestUserSig`：上游已把它移到 `application/debug`，本 skill 用的是自己带的副本（见「登录与 UserSig」）。

### 导入后的依赖冲突检查

最新分支可能带来依赖变化。导入并改完 Gradle 后，在用户授权范围内执行；用户选择自行构建时给出命令，不为已授权的同一次构建重复确认：

```
./gradlew :app:checkDebugDuplicateClasses
```

出现 `Duplicate class` 时，不要自行钉版本或改用户依赖，把报错原样转述，指向官方文档。
基线提交上两个验证工程都没有重复类。更早的提交上出现过重复类，研发已确认在官方 demo 修复。

## 工程配置

模板：`templates/snippets/gradle/`、`manifest/`、`proguard/`、`local-properties/`、`gitignore/`、`sdk-source/`。

| 项 | 做法 |
|---|---|
| `settings.gradle(.kts)` | `include` 两个模块；`tuicallkit-kt` 的 `projectDir` 映射到 `call/tuicallkit-kt`（见 `gradle/settings-*.md`） |
| 根 `build.gradle(.kts)` | `plugins {}` 里要能解析 `com.android.library` 与 `org.jetbrains.kotlin.android`，**纯 Java 宿主也要**（两个模块是 Kotlin Library）。已有的不改版本 |
| `app/build.gradle(.kts)` | 沿用已验证的双模块配置：`api(project(":tuicallkit-kt"))` 与 `implementation(project(":atomic_x"))`（见 `gradle/app-dependency-*.md`）。已有的不重复添加、不删除；这不是要求继续使用旧的 `TUILogin` |
| `gradle.properties` | `android.useAndroidX=true` 与 `atomicxCoreSdk=io.trtc.uikit:atomicx-core:<版本>`（见 `gradle/gradle-properties.md`） |
| 仓库 | `google()` + `mavenCentral()` |
| Manifest | `<application>` 加 `tools:replace="android:allowBackup"`（见 `manifest/application-attrs.md`） |
| 混淆 | `-keep class com.tencent.**{*;}`（见 `proguard/keep-tencent.md`）；R8 没有跑过，开混淆后的结果没有验证 |
| 签名类 | 复制进 `tuicallkit-kt`（见下「登录与 UserSig」） |

- `minSdk` 不低于 21；`compileSdk` 低于 34 是否构建失败没有验证过。
- **只支持根 `build.gradle(.kts)` 用 `plugins {}` 块声明插件的工程**。老式 `buildscript { classpath }` 写法没有验证。
- 不替用户升降级 AGP / Kotlin / Gradle。

### 权限与 Manifest（读合并后的 Manifest）

- **不需要在宿主 Manifest 里手写权限**。两个模块的 Manifest 会合并进宿主。基线提交上合并后带有 `INTERNET`、`RECORD_AUDIO`、
  `CAMERA`、`POST_NOTIFICATIONS`，以及一组 `FOREGROUND_SERVICE_*`。**没有** `SYSTEM_ALERT_WINDOW`、`READ_EXTERNAL_STORAGE`、
  `BLUETOOTH_CONNECT`、`WAKE_LOCK`、`VIBRATE`。以上是读合并后 Manifest 的结果，没有在运行时核对权限弹窗。
- `uses-feature` 的 camera 和 microphone 都带 `required="false"`，纯语音产品不会因为设备没有摄像头被过滤（读 Manifest 的结论，没有在 Play 控制台验证）。
- 通话界面是 `CallActivity`，前台服务是 `CallKeepAliveService`。前台服务通知图标用库自带的 `tuicallkit_icon_mic`，**不依赖宿主的 `android:icon`**。
  更早的版本缺 `android:icon` 会崩溃；最新版源码上看**很可能不再触发**，但没有实测，所以 skill 不加 icon 检查，也不把它当已知崩溃写。
- **运行时权限由 SDK 的呼叫流程处理**：不要在登录回调自动呼叫。当前已验证手动点击后可发起语音呼叫，但本轮没有记录首次授权弹窗，不能把它算作首次权限流程已验收。
- 来电横幅（`enableIncomingBanner`）和悬浮窗（`enableFloatWindow`）：基础集成不打开；最新版里它们的默认值和是否需要悬浮窗权限**没有核对**。

## 登录与 UserSig

- 登录：`LoginStore.shared.login(context, sdkAppId, userId, userSig, CompletionHandler)`，包名为
  `io.trtc.tuikit.atomicxcore.api.login.LoginStore`；回调是 `onSuccess()` / `onFailure(code, desc)`。
  依据为同基线的 `application/app/src/main/java/com/tencent/uikit/app/login/LoginActivity.kt`，并核对了 `atomicx-core 5.3.2.0` 的公开字节码 API。
  Java 直接使用公开静态字段 `LoginStore.shared`，不要猜测 `getShared()` 或 `.Companion`。
- [官方 Android 集成文档](https://trtc.io/zh/document/50991?product=call&menulabel=uikit&platform=android) 的步骤 3 仍使用 `TUILogin.login(..., TUICallback)`，原片段与文档一致。本 Skill 此次依据同版本官方 Demo 与当前设备结果改用 `LoginStore`；尚不能断言所有版本的 `TUILogin` 均不可用，文档对应版本及是否需要额外桥接应由 SDK 研发确认。
- 真机 API 29 对照：同一对照 APK、同一配置与用户，`TUILogin` 成功回调时 AtomicX 核心状态仍为 `UNLOGIN`、账号不匹配；`LoginStore` 回调时核心状态为 `LOGINED`、账号匹配。旧入口此前的手动呼叫报 `-1002`；本次官方入口后手动语音发起成功。登录状态是回调时刻快照，不代表已完整追踪旧入口的后续状态。**旧登录回调不能作为当前 Call 核心已登录的依据**。
- 复用已有登录时，核对 `LoginStore.shared.loginState` 中的登录状态与当前账号；只在该 SDKAppID / userID 已成功登录时跳过。已有 Chat 集成不自动等于 Call 已就绪，也不要直接叠加两套登录或改写用户原有业务登录。
- **本地调试签名类**：官方已把 `GenerateTestUserSig` 移到 `application/debug`，且密钥是写死的常量。本 skill 导入源码时，把一份**副本**放进 `tuicallkit-kt`（P1b）：
  包名 `com.tencent.qcloud.tuikit.tuicallkit.debug`，`genTestUserSig(userId, sdkAppId, secretKey)`，与上游只有三处差异（见 `sdk-source/generate-test-usersig.md`）。
  放在 `tuicallkit-kt` 而不是宿主，是因为纯 Java 宿主的 app 模块通常没有 Kotlin 插件，宿主里的 `.kt` 文件不会被编译。
  这个放置位置**构建验证过，没有装机跑过**；同样的代码放在宿主 app 模块里时登录成功过。
- 这个类没有任何日志或打印，不会输出 SecretKey。这只是读源码的结论，**没有用密钥值去匹配完整 Logcat 验证**；用户贴日志前仍应先删含 `secretKey` / `sig` 的行。
- Kotlin 与 Java 都可以直接调用：`genTestUserSig` 与 `TUICallKit.createInstance` 都有 `@JvmStatic`，Java 里**不需要** `.INSTANCE` 或 `.Companion`。
- 生产 UserSig 必须由业务后端签发，SecretKey 不得进入客户端。服务端 UserSig 官方文档：`https://trtc.io/zh/document/35166.md`。

### 本地调试凭证机制（红线）

- 对话里**只收 SDKAppID**。SecretKey 由用户自己填进根目录 `local.properties` 的 `call.secretKey=`；AI 不收、不读、不回显、不写进 session。
- 构建脚本把它注入 `BuildConfig`，**只在 debug 构建注入**。release 构建里 `BuildConfig.SDK_APP_ID` 是 `0`、`BuildConfig.SECRET_KEY` 是空串。
  已验证：两个工程的 dex 里搜用户填的 SecretKey，debug 1 处，release 0 处。所以 release 包里不含 SecretKey，且 release 包里本地调试登录会失败，这是预期。
- 签名类本身会随 `tuicallkit-kt` 编进 release 包，只是没人调用，也没有密钥值。判断 release 是否干净，应该搜用户填过的密钥值，不要搜类名。
- `.gitignore` 必须含 `local.properties`。
- **SecretKey 不要加引号**。曾实测带首尾引号时，引号被当成密钥内容，登录报 `70009 Failed to verify UserSig with public key`。
  构建脚本里的 `quoted` / `clean` 会去掉首尾引号和空格，但这是兜底，不是用法。
- 凭证在编译期写进 `BuildConfig`，填好后必须**重新构建**，只重装旧 APK 无效。

## 何时可以呼叫

**主叫、被叫均需先初始化 TUICallKit**。基线 `TUICallKit.kt` 的 `createInstance(context)` 会安装上下文并调用 `CallLauncher.init()`，后者注册来电状态监听与界面路由；Call 模块 Manifest 没有替代这一步的自动初始化入口。登录 snippet 已包含初始化，避免只在第一次发起呼叫时创建、导致仅接听的客户端没有界面监听。初始化不等于登录或发起呼叫，不能把 `calls` 放入初始化或登录回调。

**规则：呼叫只能由用户点击触发**（通话按钮、联系人条目点击），不得放在登录成功回调、`onCreate`、`onResume` 等自动执行位置。snippet 不带重试逻辑。

依据与边界：这条规则不是为了避开某个已确认的错误，而是产品行为：自动在登录后发起通话不是用户想要的。
在基线提交上，登录成功回调里自动呼叫是否可用：**未验证**。

## 呼叫 API 速查

| 项 | 用法 |
|---|---|
| 发起 | `TUICallKit.createInstance(context).calls(userIdList, mediaType, params, completion)`；`userIdList` 一个是 1v1，多个是多人通话 |
| 第 4 个参数 | `CompletionHandler?`（可为 null）：`onSuccess()` / `onFailure(code, desc)`。官方文档示例传 `null`，没有说明含义；本 skill 的 snippet 传 `CompletionHandler` 以便拿到错误码 |
| `mediaType` | `io.trtc.tuikit.atomicxcore.api.call.CallMediaType`：`Audio` / `Video` |
| `params` | `io.trtc.tuikit.atomicxcore.api.call.CallParams()`，可为 null |
| `CompletionHandler` | `io.trtc.tuikit.atomicxcore.api.CompletionHandler` |
| 官方文档的坑 | 官方 1v1 Kotlin 示例声明 `val callParams = CallParams()`，调用时却传 `params`，**照抄编译不过**。snippet 以编译通过的为准 |
| Java | `new CompletionHandler() { onSuccess(); onFailure(int, String) }`、`new CallParams()`、`CallMediaType.Audio`、`LoginStore.shared.login(...)` |
| 语音 / 视频 | 基线 Kotlin 测试工程已通过 `LoginStore` 登录、手动语音发起及被叫接听；模拟器音频仍未验收。官方完整 Demo 的视频画面验证不能替代本 Skill 的视频或 Java 宿主运行验收 |
| 呼叫成功 | `calls.onSuccess` 只证明本次发起成功，不能代替被叫接听、双向声音与正常挂断。画面可见不代表音频可听；旧版本的互通不替代本版本验收 |

## 可选微调 API（验证范围按功能区分）

以下方法在基线提交的 `TUICallKit.kt` 里存在（签名读自源码）。悬浮窗、横幅等仍只提供 API 指引，不自动接入，且没有在验证工程里编译或运行过。自定义铃声的说明与可选辅助修改单独见 `custom-ringtone.md`，验证状态以对应 snippet 为准；不能把编译通过当作已听到铃声。

| 微调 | 签名 |
|---|---|
| 昵称头像 | `setSelfInfo(nickname: String?, avatar: String?, completion: CompletionHandler?)` |
| 悬浮窗 | `enableFloatWindow(enable: Boolean)` |
| 来电横幅 | `enableIncomingBanner(enable: Boolean)` |
| 静音模式 | `enableMuteMode(enable: Boolean)` |
| 自定义铃声 | `setCallingBell(filePath: String?)`，只接受本地文件路径 |
| 加入已有通话 | `join(callId: String?, completion: CompletionHandler?)` |

不得编造清单之外的 API。`TUICallKit.kt` 里还有 `enableVirtualBackground`、`enableAITranscriber`、`setScreenOrientation`、`callExperimentalAPI`，本 skill 不引导使用；`disableControlButton`、`setAdapter` 已标记弃用且是空实现，**不要推荐**。

自定义铃声：官方操作说明 https://trtc.io/zh/document/59845?platform=android&product=call 。基线 `Ringtone.kt` 用 `MediaPlayer.setDataSource(filePath)` 读取实际文件，不能把电脑路径、URL 或 APK 里的 assets 名称直接当成本地路径；`setCallingBell(null)` 在该基线清空自定义路径。配置仅保存在当前进程内存，重新启动需重新设置。具体文件准备、可选修改和试听边界见 `custom-ringtone.md`。

## 登出、冷启动、被踢（只告知，不改用户代码）

- 登出：`LoginStore.shared.logout(CompletionHandler)`。签名已核对 `atomicx-core 5.3.2.0` 的公开 API，**尚未运行验证登出流程**。不要拿旧 `TUILogin.logout` 当作核心登出完成。
- 冷启动：本 skill **没有在 Android 上验证过** SDK 是否会自动恢复登录。不能假设它会自动恢复；告知用户「冷启动后请自己确认已重新登录」。
- 被踢下线 / UserSig 过期：已实际观察到被踢后旧登录成功提示仍在、来电未到，重新登录后恢复接听；这不等于已验证自动恢复或过期处理。**不给未验证的监听代码**，让用户看官方文档并确认当前登录状态。

## 后台 / 锁屏 / 被杀

**没有验证。** 合并后的 Manifest 里能看到 `CallActivity` 和前台服务 `CallKeepAliveService`，但被杀或后台时能否收到来电、能否拉起界面没有在真机上测过。
收尾话术只能说「基础集成只覆盖 App 在前台时的来电；后台、锁屏、被杀后的来电没有验证，不能当作能力承诺」。离线推送（FCM / 厂商通道）本版本不支持引导式接入，可以先看官方文档。

## 错误码速查

| 码 / 信息 | 场景 | 处理 |
|---|---|---|
| `-1002 the package you purchased does not support Basic Call ability` | 错误文本指向 Basic Call 能力，但旧登录路径未让核心正确登录时也复现过 | 先核对当前 `LoginStore.shared` 的登录状态、SDKAppID 与 userID，再核对该应用的 Call 能力。不要只看旧登录回调成功就要求买套餐；核心已正确登录且能力已确认仍失败时，保留版本、错误码与脱敏日志交 SDK 技术支持 |
| `-1001 ... The package you purchased does not support this ability` | 更早的实验中（强制 `4.3.11.59` 引擎）出现过的提示 | 与 `-1002` 是否同一问题**没有证据**，遇到时同样先核对套餐，不下结论 |
| `6017` | 参数无效，须按具体错误说明定位；本次官方 Demo 复现过 `get tinyid by userid failed` | 目标账号查找失败时，核对两端相同 SDKAppID、被叫当前已登录，呼叫列表只含对方登录 userID，不能填昵称或残留其他账号。其他参数错误不能一律解释为账号不存在 |
| `70009 Failed to verify UserSig with public key` | UserSig 校验失败 | 先检查 `local.properties` 里的 SecretKey 有没有加引号、有没有首尾空格；再核对 SDKAppID 与 SecretKey 是同一个应用的 |
| `9519` | 登录请求在发送队列等待进入操作系统网络层时超时；还没有验证到呼叫能力 | 先检查 App 的网络可用性，换一条网络做对照后再登录；不能据此断言密钥或套餐有误。换网后仍失败时，保留版本、错误码与脱敏日志，转 SDK 技术支持，不反复自动重试 |
| 登录失败且 `SDK_APP_ID` 为 `0` | release 构建，或 `local.properties` 没填 `call.sdkAppId` | debug 构建且填好后重新构建 |

`6017` 的通用参数错误定义见 [Chat SDK 官方错误码表](https://cloud.tencent.com/document/product/269/1671)。`9519` 的定义与换网对照建议来自 [Chat SDK 官方错误码表](https://www-sg.tencentcloud.com/ind/document/product/1047/34348)。本次设备测试中已观察到该登录超时，但不能将某次超时直接归因于特定 Wi-Fi 或 Key。

已接通但无声时，先区分录制、远端音频和本机播放，检查是否静音、路由及系统音量；活动轨道或音量回调不能证明最终有可听语音。优先用同版本官方 Demo 和设备对照，保留实际 SDK 版本及脱敏结果，不仅凭一次模拟器结果断言 SDK 或设备故障。`atomicx-core 5.3.2.0` 的 Android `startSpeakerTest` 已实测返回不支持，不能用该自检无声判断真实通话播放器失败；不要求用户反复运行不受支持的测试，也不向业务工程加入内部桥接诊断。

关于 `-1002`：
- 之前真机和模拟器经旧登录路径复现过；更换应用配置后也仍然失败。2026-11-25 同机对照中，改用官方 `LoginStore` 后手动发起成功，没有降级 SDK 或改变凭证。
- 这确认了原接入片段的登录路径缺漏，推翻了把本次故障直接解释为「必须换套餐/降级」的依据；不证明全部历史 `-1002` 都是同一原因，也不保证其他应用已开通能力。
- 不解读未公开的 `commercial_ability_bits` 位含义。能力位非零既不能证明本次所需能力齐全，也不能代替核心登录状态核对。
- 保留真实错误码，但先排查本 Skill 的已知登录缺漏；正确登录后仍失败，再核对 Call 能力和联系 SDK 技术支持。
- 官方 demo 的 UI 在这类错误下只闪一个 Toast，页面没有变化，用户很难定位原因；本 skill 的 `CompletionHandler.onFailure` 要把错误码展示出来。

其它错误码没有在 Android 上实测过，**不要凭记忆回答**，路由到 `trtc-docs`。

## 不得写入代码或承诺

- 要求用户在对话里发送 SecretKey；把 SecretKey 写进 session、日志或会被提交的文件；让 SecretKey 进入 release 构建。
- 在源码里留出填 SecretKey 的常量（上游签名类的写死常量已删，不得加回）。
- 把 `calls` 放进登录成功回调、`onCreate`、`onResume` 等自动执行位置。
- 照抄官方文档里 1v1 Kotlin 示例（`callParams` / `params` 不一致，编译不过）。
- 「后台 / 锁屏 / 被杀也能收到来电」作为能力承诺。
- 「视频通话已验证」「一次完整呼叫已验证」。
- 旧的 `TUICallEngine.init` 流程，或把 `TUILogin` 成功回调当作当前 AtomicX Call 核心已登录。
- 钉版本或覆盖用户已有的 AGP / Kotlin / Gradle / 依赖版本来「修」冲突。（唯一例外：`gradle.properties` 里的 `atomicxCoreSdk`，它统一的是两个导入模块之间的版本，不动用户自己的依赖。）
- 让用户在宿主 Manifest 里加 `SYSTEM_ALERT_WINDOW`、`READ_EXTERNAL_STORAGE`、`BLUETOOTH_CONNECT` 等权限，或要求宿主 `android:icon`，当作「必须」。

## 未验证项（不得写成已知行为）

- 一次包含双向声音与正常挂断的完整呼叫；本 Skill 的视频呼叫与 Java 设备运行。Kotlin 基线已确认语音发起与接听，音频仍待可靠设备复验。
- 登录回调内立即 `calls` 是否可用；运行时权限弹窗的实际表现。
- 签名类放在 `tuicallkit-kt` 里的装机运行结果（只构建过）。
- 缺 `android:icon` 在最新版上是否崩溃。
- 冷启动是否自动恢复登录；被踢与 UserSig 过期的真实触发；后台 / 锁屏 / 被杀的来电。
- 开启混淆（R8）后的运行结果。
- AGP 7 及以下、Kotlin 1.9.22 以外、`buildscript { classpath }` 写法的工程。
- `compileSdk` 低于 34 的宿主。
- 离线推送（FCM / 厂商通道）、Compose 专属适配、与 Chat 同时接入时的模块与初始化是否重复。
