# playbook: Android embed-in-app (q1 = local-dev)

> **触发条件**：`platform = android` AND `form = embed-in-app` AND `q1_usersig_source = local-dev`。
>
> **本文件性质**：指令 recipe。**禁止内嵌代码块**，所有代码与配置文本来自 `platforms/android/templates/snippets/`。
> AI 只执行 CLONE / COPY / PATCH / APPEND 四种动词，不生成代码。事实以 `integration-reference.md` 为准。
>
> **执行时机**：`flows/basic-call.md` 的 Phase 3 读本文件的「工程配置段」来提取并展示改动；Phase 4 按已确认的清单落地；
> 「对话式 PATCH」在 Phase 6.2 / 7.3 使用。其它阶段不 Read 本文件。执行范围必须与已确认的变更清单取交集：清单没列的步骤不得执行。
>
> 所有 PATCH / APPEND 先检查幂等（目标里已有同内容则跳过并告知用户），再落地。
>
> **选 snippet 的规则**：`gradle/` 下带 `-kts` / `-groovy` 后缀的，按 probe 的 `dsl`（`kts` / `groovy`）选。`settings` 与 `app` 的
> DSL 以各自文件扩展名为准（`settings.gradle.kts` 用 kts，`settings.gradle` 用 groovy），两者不一致时分别选。

---

## 工程配置段（Phase 4 落地）

| # | 动词 | 目标 | 源 / 参数 | 条件 |
|---|---|---|---|---|
| P0 | CLONE | 系统临时目录（**不在用户工程内**） | `git clone --depth 1 https://github.com/Tencent-RTC/TUIKit_Android.git "<临时目录>/TUIKit_Android"`，临时目录用 `mktemp -d "${TMPDIR:-/tmp}/trtc-call-src.XXXXXX"` 创建；GitHub 失败时改用 `https://cnb.cool/tencent/cloud/trtc/TUIKit_Android`。克隆后做 `integration-reference.md` 的「基线校验」，通过才继续 | probe `existing.tuicallkit_dir` 与 `existing.atomic_x_dir` **都已存在且已被 settings 引用**时整步跳过；其余情况都要 |
| P1 | COPY | `<工程根>/atomic_x` 与 `<工程根>/call/tuicallkit-kt` | 从 P0 的克隆里复制这两个目录（`atomic_x`、`call/tuicallkit-kt`），**不复制 `.git`、`build`、`.gradle`、`.idea`**。复制完删除 P0 的临时目录（删除前确认路径在系统临时目录下且带 `trtc-call-src.` 前缀） | 目标目录**不存在**才复制；已存在且 settings 已引用（说明用户已有这份源码）→ 跳过，不覆盖；已存在但 settings 未引用 → **不覆盖**，列为冲突，让用户决定 |
| P1b | COPY | `<工程根>/call/tuicallkit-kt/src/main/java/com/tencent/qcloud/tuikit/tuicallkit/debug/GenerateTestUserSig.kt` | `sdk-source/generate-test-usersig.md`：把代码块**原样**写成这个新文件，不改写 | probe `existing.tuicallkit_debug_usersig = false` 才写；已存在则跳过并告知（用户可能有自己的版本）。P1 被跳过（用户已有源码）时也要看这个字段，缺就写 |
| P2 | PATCH | `settings.gradle(.kts)` | `gradle/settings-kts.md` 或 `gradle/settings-groovy.md` | 无条件；已含对应 `include` 与 `projectDir` 就跳过；已有 `:tuicallkit-kt` 但 `projectDir` 指向别处 → 不改，告知并 STOP 让用户确认 |
| P3 | PATCH | 根 `build.gradle(.kts)` 的 `plugins {}` | `gradle/root-kotlin-plugin-kts.md` 或 `-groovy.md`，**只补缺的行** | probe `existing.root_has_kotlin_plugin = false` 或 `existing.root_has_library_plugin = false`；`root_plugin_style = buildscript` 时**不改**，列入「你需要手动做」 |
| P4 | PATCH | `<app 模块>/build.gradle(.kts)` 的 `dependencies {}` | `gradle/app-dependency-kts.md` 或 `-groovy.md`（两行：`:tuicallkit-kt` 与 `:atomic_x`，**缺哪行补哪行**） | probe `existing.app_depends_tuicallkit = false` 或 `existing.app_depends_atomic_x = false` |
| P5 | APPEND | `gradle.properties` | `gradle/gradle-properties.md`（`android.useAndroidX` 缺失时补；`atomicxCoreSdk` 仅在默认版本不一致、且尚未覆盖时补） | probe `existing.use_androidx = missing`，或 `existing.atomicx_core_sdk_overridden = false` 且 `existing.atomicx_core_defaults_consistent = false`；默认版本读不到时先核对，不猜。`use_androidx = false` 时**不改**，列入「你需要手动做」；已有 `atomicxCoreSdk` 不改，只告知 |
| P6 | PATCH | `<app 模块>/src/main/AndroidManifest.xml` | `manifest/application-attrs.md` | probe `existing.manifest_replace_allow_backup = false` |
| P6b | PATCH | 同上，CallActivity 节点 | `manifest/call-activity-theme.md` | probe `call_theme.status = incompatible` 时列入预览；`unknown` 时先说明限制并确认是否采用单独主题。只有已确认此项才执行，已有兼容主题就跳过；不更改整个 App 主题 |
| P7 | APPEND | `<app 模块>/proguard-rules.pro` | `proguard/keep-tencent.md` | probe `existing.proguard_keep_tencent = false`；文件不存在就新建，并提示用户确认 release 的 `proguardFiles` 引用了它 |
| P8 | PATCH | `<app 模块>/build.gradle(.kts)` | `gradle/build-config-kts.md` 或 `-groovy.md`（两处：读取逻辑 + `android {}` 内） | probe `existing.build_config_injected = false`；已有同名的 `buildFeatures` / `buildTypes` / `debug` / `release` 块要把行并入，不新建第二个 |
| P9 | APPEND | `<工程根>/.gitignore` | `gitignore/local-properties.md` | probe `existing.gitignore_has_local_properties = false`；没有 `.gitignore` 就新建 |
| P10 | APPEND | `<工程根>/local.properties` | `local-properties/call-debug.md`，仅提取缺失的键：`<SDKAppID>` 换成 `session.sdkappid`（`placeholder-only` 时写 `0`）；新增的 **`call.secretKey=` 保持空** | probe `existing.local_properties_has_sdkappid_key = false` 或 `existing.local_properties_has_secretkey_key = false`。分别补缺，两个键都存在才跳过；已有键和值均**不改**（不得为定位该行而 Read 文件），只告知应填的 SDKAppID，由用户自己改 |

### 顺序与后续

- P0 → P1 → … → P10 顺序执行。**`.gitignore`（P9）排在 `local.properties`（P10）之前**：先保证凭证文件会被忽略，再创建它。
  P9 与 P10 必须在同一次落地里都完成，只做其中一个视为未完成。
- 改完 Gradle 后必须同步（Sync）并构建。默认指导用户执行；用户明确要求 AI 代跑或已授权构建时，在该授权范围内直接执行，不重复询问同一次构建。需要新增宿主权限时按宿主机制处理。
- 导入后让用户运行依赖冲突检查（命令见 `integration-reference.md`）；出现 `Duplicate class` 不要自行钉版本。
- App 的 `minSdk` 低于 21、`compileSdk` 低于 34：**不改**，告知用户。
- 用户明确跳过某文件（session `skipped_platform_configs`）则该文件的步骤全部跳过，Phase 5 verify 时对应失败项只提醒、不自动修。
- 不新增 Gradle 插件、不改 `gradle-wrapper.properties`、不改 AGP / Kotlin / Gradle 版本。
- `local.properties` 里有 `sdk.dir`，**绝不覆盖**，只追加。

### SecretKey 约束（硬规则）

- 步骤 P10 写入后，AI 之后任何 turn 都**不得 Read `local.properties`**（用户可能已填入 SecretKey）。需要核对 `sdkAppId` 时让用户自己看，AI 只告知值。
- 同理不 Read `*.keystore`、`keystore.properties`、`secrets.*`、`.env`、`GenerateTestUserSig*`。
- verify 只检查 `call.sdkAppId` 键的值与键是否存在，不输出 `call.secretKey` 行的内容。
- 不得把 SDKAppID 以外的任何凭证写进 session、日志或其它文件。

---

## 对话式 PATCH（Phase 6.2 / 7.3，用户确认后执行）

这些步骤改的是**用户自己的代码**，必须先展示改动、确认后才落地。位置由用户指定，AI 不猜。

语言按**用户指定的那个文件**的扩展名选：`.kt` 用 `templates/snippets/kotlin/`，`.java` 用 `templates/snippets/java/`，不混写。
其它扩展名（如 `.kts`、`.groovy`）不 PATCH，转 `manual-paste`。

| # | 动词 | 目标 | 源 | 条件 |
|---|---|---|---|---|
| D1 | PATCH | 用户指定的登录处 | `<语言>/login-local-dev.md`；并确保文件顶部有 `<语言>/imports.md` 里的 import（已有的不重复）；`BuildConfig` 与该文件不在同一个包时再加 `import <namespace>.BuildConfig` | 用户选择 patch |
| D2 | PATCH | 用户指定的「点击呼叫」处理方法内 | 按 `q3_media_type` 选 `<语言>/calls-audio.md` 或 `<语言>/calls-video.md`；`both` 默认用 `calls-video.md` 并告知可改 `CallMediaType.Audio` | 用户选择 patch |

约束：

- D2 的目标位置是**点击事件处理方法**。目标若是登录成功回调、`onCreate`、`onResume`，拒绝并让用户换位置。
- D1 / D2 都可选 `manual-paste`（只展示代码和位置说明，用户自己粘）或 `skip`（只记 `pending_todo`）。
- `login-backend.md` 当前版本**不 PATCH**，只在用户问「生产环境怎么写」时作为参考展示。
- `<语言>/login-local-dev.md` 里引用 `BuildConfig`：P8 已把它接好。用户拒绝了 P8（`skipped_platform_configs` 含 build 文件）时不得做 D1，改 `manual-paste` 并说明原因。
- 没有「最小验证页」：项目里没有登录处或呼叫入口时，不得代为新增界面（Activity / 布局 / 导航），只能 `manual-paste` 或 `skip`。

---

## 与 backend playbook 的差异

`embed-in-app-backend.md` 只给官方服务端 UserSig 文档指引，不改项目，不写 `local.properties`，不加 `BuildConfig` 凭证注入。

---

## verify 覆盖（`platforms/android/tools/android_verify.py`）

- `settings.gradle(.kts)` 含 `:tuicallkit-kt`、`:atomic_x` 与 `projectDir` 映射；`atomic_x/build.gradle` 与 `call/tuicallkit-kt/build.gradle` 存在
- 根 `plugins {}` 里有 Kotlin Android 插件与 Library 插件
- `<app 模块>` 依赖含 `:tuicallkit-kt` 与 `:atomic_x`
- `call/tuicallkit-kt/.../tuicallkit/debug/GenerateTestUserSig.kt` 存在
- 两个源码模块默认 `atomicx-core` 版本一致，或 `gradle.properties` 用 `atomicxCoreSdk` 统一；已有覆盖时核对其与 Call 模块默认版本的差异
- `gradle.properties` 含 `android.useAndroidX=true`
- `AndroidManifest.xml` 含 `tools:replace` 且包含 `android:allowBackup`
- 通话页面主题：解析 Application / CallActivity 覆盖与本地 style 的继承关系；已知不兼容为 error，无法解析的外部资源 / 变体为 warn，不按名称误判为通过。仍需构建及实际页面启动验证
- `proguard-rules.pro` 含 `-keep class com.tencent.**{*;}`
- app 构建文件里 `SECRET_KEY` 只出现在 `debug {}` 的 `buildConfigField` 里，`release {}` 里是空串
- `local.properties` 含 `call.sdkAppId` 键且与 session 一致；`call.secretKey` 键存在（**值是否为空只报「已填 / 未填」，不输出内容**）
- `.gitignore` 含 `local.properties`；`local.properties` 没有被 git 跟踪
- 项目内任何被 git 跟踪的文件里都没有疑似 SecretKey 字面量（按「32 位以上十六进制串」「`secretKey` 赋值」两种规则匹配，命中只报文件和行号，**不输出命中的内容**）
