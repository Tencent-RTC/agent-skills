# platforms/android/flows/basic-call — Android AI 运行时流

> **触发条件**：`platforms/android/ROUTER.md` 判定 `platform = android` 且 `form = embed-in-app`。
>
> **本文件性质**：AI 运行时 orchestration，按 Phase 顺序推进，STOP 点明确。
>
> **代码与配置文本的来源永远是 `platforms/android/templates/snippets/`，指令来源永远是
> `platforms/android/playbooks/embed-in-app-<q1>.md`，事实来源永远是 `platforms/android/playbooks/integration-reference.md`**。
> 本文件不含 Kotlin / Java / Gradle 代码，不生成代码。
>
> **推进方式**：探测 → 展示全部改动 → 用户一次确认 → 落地 → 校验。**确认之前禁止任何 Edit / Write / Bash 用户工程文件**
> （skill 自己的工作目录 `.trtc-call/` 与 `.trtc-session.yaml` 不算用户工程文件，Phase 2 起允许写入）。
>
> **本流程的范围**：要把官方仓库里的 `atomic_x` 和 `call/tuicallkit-kt` 两个目录的**源码**复制进用户工程（Phase 3 / 4）；
> 本地调试凭证放 `local.properties`，只在 debug 构建注入；不新增任何界面（没有验证页）。

---

## Session 写入规约

所有 session 写入必须用两步 CAS，不得直接编辑 `.trtc-session.yaml`。本流程使用 Session 脚本的绝对路径入口，读取和写入都带 `--project-root`，不依赖终端当前目录；不要从用户工程根直接执行 `python3 -m tools.session`。

**Step 1** 读版本号：
```bash
python3 "<当前 trtc skill 目录>/tools/session.py" read --project-root "<用户项目根目录>" --field state_version
```
**Step 2** 批量写入（单字段也用 write-batch）：
```bash
python3 "<当前 trtc skill 目录>/tools/session.py" write-batch --project-root "<用户项目根目录>" \
  --updates '{"field1": "value1"}' --expected-version N
```
exit 3（冲突）→ 重读版本号和本次要更新的字段，重新合并后重试一次；仍失败则停止写入，说明进度暂未保存，让用户选择稍后继续或手动检查，不自动重置已有进度。

**列表字段的「追加」**（本 flow 里写作 `pending_todos += …`、`skipped_platform_configs += …`）：`write-batch` 对列表是整体覆盖，不是追加。
做法：先 `read --field <字段名>` 取当前值，把新项并进去，再把完整列表整体写回。
exit 1（参数错误）→ 停下排查，不重试。

凡本 flow 里「写 X = Y」均指上述 write-batch。同一 Phase 内的多个字段合并成一次调用。

**SecretKey 永远不进 session、不进对话、不进日志。**

---

## 顺序总览

```
Phase A   SDKAppID                读 session.sdkappid；没有则回收集流程
Phase 1   两个问题                 Q1 UserSig 来源 + Q3 媒体类型，一次问完
Phase 2   工程探测                 android_probe.py → blockers / 现状
Phase 3   改动预览 + 一次确认       展示全部改动（含导入源码、含你需要手动做的）→ STOP 等确认
Phase 4   落地                     按 playbook 执行，逐项汇报
Phase 5   校验                     android_verify.py → 自然语言汇报
Phase 6   待办与登录接入            pending 清单 + 登录处 patch + 登录相关 API 告知
Phase 7   呼叫触发 + 跑起来         呼叫处 patch + 填 SecretKey + 运行 + 结果分支
Phase 8   收尾                     明确"仅覆盖前台来电" + 微调菜单
```

**顺序硬门**：Phase N 完成前禁止进入 Phase N+1。每个 Phase 结束写 `current_phase`。

### 续接

ROUTER 判定 `active_flow = basic-call` 时，按 `current_phase` 回到对应 Phase 的开头继续：

| `current_phase` | 回到 |
|---|---|
| `phaseA` / 空 | Phase A |
| `phase1` | Phase 1 |
| `phase2` | Phase 2（重跑 probe；先 `read` 记录的 `app_module`，带上 `--app-module`） |
| `phase3` | Phase 3（重新展示改动并等确认） |
| `phase4` | Phase 4（沿用已存在的改动前快照，**不要重拍**；已完成的步骤靠幂等检查跳过） |
| `phase5` / `phase6` / `phase7_3` / `phase7_5` | 对应 Phase |

续接只补未完成项：`dialog_patch_login.status = applied` 或 `dialog_patch_call_trigger.status = applied` 时，先核对记录的位置和已有审计，不再次插入相同代码或重复询问位置。`manual` / `skipped` 继续保留待办，除非用户明确要求现在补接，否则不重新询问同一选择。`login_extra_api_told = true` 时不重复整段 API 告知。未保存成功的状态不能当作已完成；已有代码但缺少审计时先说明无法确认，不覆盖原快照。

---

## Phase A — SDKAppID

**目的**：只确认 SDKAppID，**永不收集 SecretKey**。

**短路**：session 有 `sdkappid`（非空、大于 0，由根分发器的收集流程写入）→ 写
`phase_a_state = has-sdkappid`、`q8_sdk_app_id = <sdkappid>`，直接进 Phase 1。

**等待回复**：`phase_a_state = awaiting-sdkappid` → 本轮用户消息就是对「请发 SDKAppID」的回复，按下表第 1 行的校验处理，不再重弹问题。

**没有 `sdkappid`**（用户直接进入本 skill 或老 session）→ `AskUserQuestion` 单选：

| # | label | value | 动作 |
|---|---|---|---|
| 1 | 我有 SDKAppID，现在给你 | `has` | **不要 Read 共享的 `collect-sdkappid.md`**（它的前置断言和出口是给根分发器用的，会重复询问）。直接说："好，请把 SDKAppID（纯数字）发给我。SecretKey 不用发到对话里，后面我会告诉你填到哪个文件的哪一行。" 先写 `phase_a_state = awaiting-sdkappid`，然后 STOP 等回复；下一轮读到 `phase_a_state = awaiting-sdkappid` 时，不再弹本表，直接把用户这条消息当作回复处理：若 trim 后匹配 `^\d{8,12}$`，写 `sdkappid = <int>`、`sdkappid_state = collected`、`phase_a_state = has-sdkappid`、`q8_sdk_app_id = <int>`、`current_phase = phase1`，进 Phase 1；不匹配则提示"这看起来不是 SDKAppID（应是 8–12 位纯数字），请再发一次，或选择先用占位走完流程"，保持等待（用户说"取消 / 先占位"则按第 2 行处理）。回复里含疑似 SecretKey 时按下面的规则处理，不得写入 |
| 2 | 还没有，先用占位走完流程 | `placeholder-only` | 写 `phase_a_state = placeholder-only`；`local.properties` 里 `call.sdkAppId` 写 `0`；`pending_todos += {field: "TRTC SDKAppID", location: "local.properties (call.sdkAppId / call.secretKey)", note: "运行前自己填 call.sdkAppId 与 call.secretKey，然后重新构建"}`；告知"代码能编译，但登录会失败，运行前必须填好"，进 Phase 1 |

用户回复里若含疑似 SecretKey（≥ 32 位十六进制串，或"SecretKey"后跟长串）：不复述、不使用、不写入任何地方，回复：

> 你的消息里好像包含了 SecretKey。我不会使用它，也不会写进任何文件。它已经出现在对话里，建议到 TRTC
> 控制台重置这个密钥。以后只需要把 SDKAppID 发给我，SecretKey 你自己填到本地文件里。

**出口**：`phase_a_state ∈ {has-sdkappid, placeholder-only}`，否则禁止进入 Phase 1。进入 Phase 1 时一并写 `current_phase = phase1`。

---

## Phase 1 — 两个问题

一次 `AskUserQuestion` 发出，多题一 turn。

**Q1 — UserSig 来源**

| # | label | value |
|---|---|---|
| 1 | 本地调试 —— 在客户端用 SDKAppID + SecretKey 签名，最快跑起来 | `local-dev` |
| 2 | 生产环境 —— 先按官方文档完成服务端 UserSig（当前版本仅提供指引） | `backend` |

写 `q1_usersig_source`。`backend` → Read `playbooks/embed-in-app-backend.md` 执行 handoff，写
`phase1a_blocked = backend-usersig-integration-deferred` 后 STOP。**禁止继续探测或改项目。**

**Q3 — 媒体类型**

| # | label | value |
|---|---|---|
| 1 | 仅语音 | `audio` |
| 2 | 仅视频 | `video` |
| 3 | 语音和视频都支持 | `both` |

写 `q3_media_type`、`current_phase = phase2`。两个字段都写入后才能进 Phase 2。

> 视频通话在本 skill 的验证里只做过编译，没有真正呼叫过。选了 `video` / `both` 时，Phase 3 展示改动之前先如实说一句。

---

## Phase 2 — 工程探测

在任何文件落盘前运行只读探测：

```bash
python3 "<trtc-call skill 目录>/platforms/android/tools/android_probe.py" \
  --project-root "<用户项目根目录>" \
  --output "<用户项目根目录>/.trtc-call/project-profile.json"
```

> 用户选定 app 模块之后重跑时，追加 `--app-module "<模块目录名>"`。

必须直接读取 JSON 的 `blockers`、`warnings`、`dsl`、`settings_file`、`root_build_file`、`root_plugin_style`、`app_module`、
`app_modules`、`app_build_file`、`app_manifest`、`min_sdk`、`compile_sdk`、`host_language`、`git_available`、`existing`。
**禁止 AI 再自行 grep 另做一份判断。**

> `existing` 里是各步骤的「已有 / 缺」布尔值，名字对应 playbook 的条件列（`atomic_x_dir`、`tuicallkit_dir`、`settings_includes_tuicallkit`、
> `app_depends_tuicallkit`、`app_depends_atomic_x`、`atomicx_core_sdk_overridden`、`tuicallkit_debug_usersig`、`root_has_kotlin_plugin`、`root_has_library_plugin`、`use_androidx`、`manifest_replace_allow_backup`、
> `proguard_keep_tencent`、`build_config_injected`、`local_properties_has_sdkappid_key`、`local_properties_has_secretkey_key`、
> `gitignore_has_local_properties`）。除 `use_androidx`（`"true"` / `"false"` / `"missing"`）外都是布尔值；另有 `settings_includes_atomic_x`、`settings_tuicallkit_projectdir_ok`、`settings_tuicallkit_projectdir_other`、`manifest_has_tools_ns` 等辅助键。
> 这些标志来自对 Gradle 文件的文本匹配，不是 Gradle 的解析结果；读不到的（变量、脚本插件等）按「缺」处理，落地前的预览里让用户确认。探测**只报键是否存在，不输出 `local.properties` 里任何值**。
>
> `.trtc-call/` 不含任何凭证，但仍应确保 `.gitignore` 忽略它；若项目是 git 仓库且未忽略，提醒用户（不替用户改）。

- `blockers` 非空：把每条 `message` 转成自然语言告诉用户，写 `phase3a_blocked = <message>`，STOP。
  - `no-gradle-project`：当前目录不是 Gradle 工程根（没有 `settings.gradle(.kts)`）。可能是路径不对，或在 `app/` 子目录里打开了，请切换到含 `settings.gradle(.kts)` 的那一层。
  - `no-app-module`：没找到应用模块（没有应用了 `com.android.application` 插件的模块），本流程只处理 App 工程，不处理纯库工程。
  - `no-git`：本机没有 `git`，无法克隆官方源码。告知请先安装 git，或由用户自己把官方仓库里的 `atomic_x` 和 `call/tuicallkit-kt` 复制到工程根目录后再来（给出官方仓库地址，见 `integration-reference.md`）。
- `warnings` 逐条转自然语言，并按下表处理：

| warning | 处理 |
|---|---|
| `multiple-app-modules` | 用 `AskUserQuestion` 让用户选要接入的模块（选项取自 `app_modules`）；写 `app_module`，然后**带 `--app-module <所选>` 重跑 probe**。续接时先 `read` 记录的 `app_module` 再带上 |
| `root-plugin-style-buildscript` | 根工程用老式 `buildscript { classpath }` 声明插件，没有验证过。列入 Phase 3「你需要手动做」，不改根构建文件 |
| `min-sdk-too-low` | 列入「你需要手动做」：把 App 的 `minSdk` 提到 21 及以上；不替用户改 |
| `compile-sdk-low` | 告知已验证的宿主 `compileSdk` 是 34，低于 34 是否可用没有验证；不替用户改。源码模块各自的编译版本见 `integration-reference.md`，不能说两者都是 34 |
| `use-androidx-false` | 列入「你需要手动做」：`gradle.properties` 里 `android.useAndroidX` 是 `false`，两个模块需要它为 `true`；不替用户改 |
| `import-dir-conflict` | `atomic_x/` 或 `call/` 目录已存在，但没有被 `settings.gradle(.kts)` 引用，不能确定它是不是官方源码。**不覆盖**，`AskUserQuestion`：我自己处理这两个目录后再来（写 `phase3a_blocked = import-dir-conflict`，STOP）/ 把它们当作已有的官方源码使用（只补 Gradle 配置，不复制；告知这份源码没有被校验过）|
| `tuicallkit-already-present` | settings 已声明 `:tuicallkit-kt`（可能来自 Chat 的集成），**不代表源码、映射和依赖均完整**。按 playbook P0–P4 的各自条件补缺项；只有实际存在的目录、include、映射或依赖才标「已有，跳过」，不覆盖已有源码，映射指向别处时停下确认。已有登录按 Phase 6.2 核对 `LoginStore` 的当前应用与账号后复用；不要仅因 Chat 登录成功就跳过，也不另加重复登录。与 Chat 同时接入时模块与初始化是否重复，**本 skill 没有验证过**，如实告知 |
| `release-minify-enabled` | 告知 release 已开混淆，我会加上 SDK 需要的保留规则，但开混淆后的运行结果没有验证过，请用 release 包实测 |
| `call-theme-incompatible` | 通话页面需要 AppCompat 派生主题。将仅针对 CallActivity 的主题配置列入 Phase 3 改动预览，不替换整个 App 的主题；按 `manifest/call-activity-theme.md` 处理 |
| `call-theme-unknown` | 说明自定义资源、变体覆盖或占位符导致无法静态确认；展示仅为通话页面配置兼容主题的可选改动，由用户确认。用户保留原主题时记录待办，后续检查合并产物并实际启动页面，不把未知当作通过 |

- `blockers` 为空 → 写 `project_profile_path = .trtc-call/project-profile.json`、`app_module`、`current_phase = phase3`，进 Phase 3。

---

## Phase 3 — 改动预览 + 一次确认

Read `playbooks/embed-in-app-local-dev.md`，按「工程配置段」提取步骤，**与 probe 结果取交集**
（已满足的步骤标记「已有，跳过」，不展示 diff）。

按 `q3_media_type` 裁剪：权限声明由库 Manifest 合并，不额外添加「相机权限」声明；这不代表运行时授权已验证。`video` / `both` 只影响后面的呼叫 snippet。

**一次性展示三块：**

**① 我会改的（给 diff）**
- **引入官方通话组件**（P0–P1）：说明：
  > 我会自动将官方通话组件引入你的项目，并完成依赖配置，你无需手动复制。基础接入会保留组件原有实现；如需定制界面或行为，可以进一步说明需求。
  列出将新增的 `atomic_x/` 和 `call/tuicallkit-kt/` 目录，不展示每个文件的 diff。版本和关键接口仍按 `integration-reference.md` 核对；实际导入提交与验证基线不同时，说明差异及尚待验证的范围，不能把接口存在说成已验证兼容。升级维护说明放在 Phase 8，不在此要求用户后续手动复制或禁止用户定制源码。
- **新增一个文件**（P1b）：`call/tuicallkit-kt/src/main/java/com/tencent/qcloud/tuikit/tuicallkit/debug/GenerateTestUserSig.kt`。这是官方 demo 里签名类的副本，已去掉写死的 SDKAppID 和 SecretKey，改成由调用方传入。放在 `tuicallkit-kt` 里，是因为纯 Java 的 App 模块通常不会编译 `.kt` 文件。它只在 debug 的本地调试登录里用
- `settings.gradle(.kts)`：两行 `include` 和一行 `projectDir` 映射
- 根 `build.gradle(.kts)`：缺的插件行（只补缺，不改版本）
- `app/build.gradle(.kts)`：依赖两行（`:tuicallkit-kt` 与 `:atomic_x`，沿用本版本已验证的双模块配置）；读取 `local.properties` 的逻辑；`buildFeatures` 与 debug / release 的 `BuildConfig` 字段。要如实说明：调试凭证**只在 debug 构建注入**，release 构建里是空值
- `gradle.properties`：`android.useAndroidX=true`（缺时）；仅在两个源码模块默认版本不一致、且尚未设置覆盖时补 `atomicxCoreSdk=io.trtc.uikit:atomicx-core:<版本>`；若导入版本已经统一则跳过，不套用旧基线的冲突结论
- `AndroidManifest.xml`：`tools:replace="android:allowBackup"`（与必要的 `xmlns:tools`）
- 主题需要修复时：按 `manifest/call-activity-theme.md` 展示 CallActivity 的单独主题配置；保留宿主 Application 和其它 Activity 的主题。已有兼容配置就跳过；不按主题名字猜测自定义继承链
- `proguard-rules.pro`：一条保留规则
- `.gitignore`：忽略 `local.properties`
- `local.properties`：追加 `call.sdkAppId`，**`call.secretKey` 留空**

**② 需要你手动做的（我只指路，不替你改）**
- `min-sdk-too-low` / `use-androidx-false` / `root-plugin-style-buildscript` 对应的改动
- 在 Android Studio 里 Sync 并构建一次，然后按 `integration-reference.md` 的命令检查依赖冲突
- 应用的 Release 配置：上线前改成后端签发 UserSig（见 Phase 8）

**③ 你的 SecretKey**

> SecretKey 不要发给我。等下我会告诉你在 `local.properties` 里填哪一行。它只会在 debug 构建里生效，release 构建里没有。
> 上线前请改成服务端签发 UserSig。

然后 `AskUserQuestion`：

| # | label | value |
|---|---|---|
| 1 | 确认，开始改 | `apply` |
| 2 | 有几处我想自己改 | `partial-skip`（追问具体哪些文件，写 `skipped_platform_configs += <文件>`；选了「导入源码」自己做时，给出两条命令让用户自己执行：克隆、复制两个目录，说明复制后回来继续，写 `import_by_user = true`，Phase 4 跳过 P0–P1，**但仍执行 P1b（签名类）**；Phase 5 verify 会检查目录和签名类文件在不在） |
| 3 | 取消 | `abort`（STOP，不改任何文件） |

只有 `apply` / `partial-skip` 才进入 Phase 4。写 `phase3_decision = <value>`、`current_phase = phase4`。

**进入 Phase 4 之前，先拍一次改动前快照**（只记路径和哈希；`local.properties` 只记是否存在，不记内容）。
**若 `.trtc-call/android-baseline-phase4.json` 已存在且 `current_phase = phase4`**（说明是 Phase 4 落地中断后的续接），**不要重拍**，沿用旧基线，否则审计无法证明「只改了确认过的文件」：

```bash
python3 "<trtc-call skill 目录>/platforms/android/tools/android_audit.py" snapshot \
  --project-root "<用户项目根目录>" \
  --output "<用户项目根目录>/.trtc-call/android-baseline-phase4.json"
```

> **基线和审计结果每一步各存一份，不覆盖**：`android-baseline-<步骤>.json` 是该步骤改动前的快照，`android-audit-<步骤>.json` 是该步骤的审计结果。
> 基础接入的步骤名为 `phase4`、`login`、`call`；可选微调按其文档另存独立快照，不覆盖基础接入的记录。**必须先拍快照、再改文件**，顺序反了审计就证明不了任何事。

---

## Phase 4 — 落地

只执行 Phase 3 已展示并确认的步骤，顺序按 playbook：P0 → P1 → P2 → … → P10。

- P0 克隆前再确认一次目标目录仍不存在；克隆失败（网络、两个地址都不通）则停下，原样转述报错，不手写源码代替，告知用户可以自己克隆后复制，再回来继续。
- P0 之后必须做「基线校验」（`integration-reference.md`）；缺关键签名就停下告知用户，不继续复制；提交不同但签名都在，如实告知用户后继续，并写 `android_import_commit = <实际提交>`。
- 复制完成并清理临时目录后，汇报新增了哪两个目录。
- 每个 PATCH / APPEND 先检查幂等，已有则跳过并告知。
- `local.properties` 只追加缺失的配置键：`call.sdkAppId` 缺失时填 `session.sdkappid`（`placeholder-only` 时填 `0`），`call.secretKey` 缺失时追加空键；已有值均不覆盖。**写入后 AI 不得再 Read 该文件。**
- 任一步失败：停下，报告已完成/未完成的项，不继续后续步骤，不回滚用户其它文件。
- 完成后逐文件汇报 ✅ / ⏭ 跳过 / ❌ 失败。

**落地后必须审计**，确认只改了用户确认过的文件：

```bash
python3 "<trtc-call skill 目录>/platforms/android/tools/android_audit.py" audit \
  --project-root "<用户项目根目录>" \
  --baseline "<用户项目根目录>/.trtc-call/android-baseline-phase4.json" \
  --output "<用户项目根目录>/.trtc-call/android-audit-phase4.json" \
  --allow "settings.gradle.kts 或 settings.gradle" \
  --allow "<probe.root_build_file>" \
  --allow "<probe.app_build_file>" \
  --allow "gradle.properties" \
  --allow "<probe.app_manifest>" \
  --allow "<app 模块>/proguard-rules.pro" \
  --allow "local.properties" \
  --allow ".gitignore" \
  --allow-dir "atomic_x" \
  --allow-dir "call/tuicallkit-kt"
```

`--allow` / `--allow-dir` 只列 Phase 3 中用户确认的文件与目录；用户选择自己改（`skipped_platform_configs`）的文件、已有而被跳过的步骤对应的文件不要列。读取 JSON 的 `status`：

| status | 处理 |
|---|---|
| `matched` | 通过，写 `current_phase = phase5` |
| `no-op` | 只有当落地汇报里**每一步都是「已有，跳过」**（幂等重跑）才算通过，写 `current_phase = phase5`。只要汇报里有任何一步是 ✅ 已写入，却审计为 `no-op`，说明快照拍晚了（顺序反了）或文件没真正写入：告知用户并重新检查，不进入 Phase 5 |
| `diverged` 且 `changes.forbidden` 非空 | **停下**。`gradle/wrapper/gradle-wrapper.properties`、版本目录（`libs.versions.toml`）、签名文件（`*.jks` / `*.keystore`）被改动，这违反约定，建议用 `git diff` 查看并还原，不继续 |
| `diverged` 且仅有 `changes.unplanned` | **停下**。用自然语言列出多改了哪些文件（只说路径和「新增 / 修改 / 删除」），问用户保留还是还原；不替用户还原，用户确认前不进入 Phase 5 |
| 退出码 2（`status = error`，错误 JSON 可能在 stderr） | 先看错误原因：`--allow` 含 `..` 或绝对路径是参数写错，修正后重跑，**不要重拍快照**；基线缺失或不匹配才是重新拍快照，只对「当前状态」再校验，并如实说明本次无法证明改动范围 |

> `android_probe.py` 有 blocker、`android_verify.py` 有 error、`android_audit.py` 判 diverged 时退出码都是 1，但 stdout 仍有完整 JSON，照常读取，不要当成工具崩溃。
>
> 审计对 `local.properties` 只记是否存在，不记内容，所以对它只能证明「存在」，不能证明「只追加了我们那两行」。如实告知，不夸大。

---

## Phase 5 — 校验

```bash
python3 "<trtc-call skill 目录>/platforms/android/tools/android_verify.py" \
  --project-root "<用户项目根目录>" \
  --app-module "<session.app_module>" \
  --sdkappid <session.sdkappid；placeholder-only 时省略> \
  --media-type "<q3_media_type>"
```

读取 JSON 的 `checks`，用自然语言汇报：先说通过了什么，再逐条说 `ok = false` 的项。

| 情况 | 处理 |
|---|---|
| `level = error` 且失败 | 告诉用户具体问题。自动修的范围**仅限 Phase 3 已确认且不在 `skipped_platform_configs` 里的文件**（settings、根 / app 构建文件、`gradle.properties`、Manifest、proguard、`.gitignore`）；用户选择自己改的文件，只指路不修。先说明具体修复，在已有授权范围内继续，不重复索要同一授权；需要扩大范围时另行确认。修完用 Phase 4 同一份基线（`android-baseline-phase4.json`）、同一组 `--allow` 重跑审计，再重跑 verify，最多 3 轮，仍失败则列清单 STOP |
| `level = warn` 且失败 | 不阻塞。`secret_key_filled` → 提醒运行前自己填；`dependencies_synced` / 构建相关 → 提醒在 Android Studio 里 Sync 并构建；`call_activity_theme` 无法确认 → 追加合并主题与页面启动验证待办，不能称主题兼容已通过 |
| `secret_not_in_release_config` / `local_properties_not_tracked` / `no_secret_literal_in_source` 失败 | **高优先级**：告诉用户有 SecretKey 泄漏风险，建议到控制台重置该密钥；**不要把命中的内容复述出来**，只说文件和行号 |

校验输出里不会含 SecretKey；若用户贴来的日志里含 `secretKey` / `sig` / `string to sign` 行，先提醒其删除再继续。

**退出门**：凭证隔离 / 跟踪 / 疑似泄漏的失败项必须先处理，保持 `current_phase = phase5` 并 STOP；不得带着泄漏风险继续。
其它 error 若属于已确认、未跳过的文件，也要保持 `phase5`，修好并重跑后才继续。
用户明确选择自己改的文件，记录未通过项到 `pending_todos`，告知尚未验证，不能称为校验通过；只有没有未处理 error，或剩余项全是这类显式跳过项时，才写 `current_phase = phase6`。

---

## Phase 6 — 待办与登录接入

### 6.1 pending_todos

若 `pending_todos` 非空，逐条展示；有 `skipped_platform_configs` 则列出「这些文件你选择了自己改」。

### 6.2 登录与呼叫入口的接入位置

**目的**：把登录调用放到用户的登录成功处，把呼叫调用放到用户的「点击呼叫」处。登录页、通话按钮是**用户自己 App 的界面**，skill 不设计界面。

> **硬约束（6.2 / 7.3 全程适用）**：
> 1. 只能改用户**自己指定**的文件和方法；**不得新增任何源文件（Activity / Fragment / 布局）、不得改 `Application` 入口、不得改导航**。
> 2. 用户的项目里没有登录处或呼叫入口时，**不得自己现编登录页 / 呼叫界面**；只能 `manual-paste` 或 `skip`。当前没有「最小验证页」。

`AskUserQuestion` 单选：**「你的项目里已经有登录和发起通话的地方吗？」**

| # | label | value |
|---|---|---|
| 1 | 有，我告诉你在哪个文件、哪个方法，你帮我加进去 | `patch` |
| 2 | 给我代码和位置说明，我自己粘 | `manual-paste` |
| 3 | 先跳过 | `skip` |

`tuicallkit-already-present` 时先核对现有登录入口：只有当前 SDKAppID / userID 的 `LoginStore.shared` 已成功登录，才复用它并跳过重复登录；Chat 或 `TUILogin` 的成功回调不能代替这个核对。无法确认时让用户确认已有初始化和登录位置，不盲目叠加两套登录，也不自动改写其 Chat 登录代码。

- `patch`：问用户登录方法所在文件和方法名（自由文本）；该文件可能含用户自己的密钥配置，Read 后**若发现疑似 SecretKey（≥ 32 位十六进制串、`secretKey` / `SECRET_KEY` 赋值），不得复述或写入任何地方**，只按 Phase A 的提示话术提醒用户；`local.properties`、`*.properties`、`secrets.*`、`.env`、`GenerateTestUserSig*` 这类配置文件不得 Read。找不到则让用户改（最多 3 次，之后转 `manual-paste`）。
  文件扩展名不是 `.kt` / `.java` 时转 `manual-paste`。
  展示「方法所在段落 + PATCH 后效果」（≤ 15 行上下文 + 变更），确认后落地：
  - 落地前先对项目拍快照（命令同 Phase 3 末尾，`--output` 用 `.trtc-call/android-baseline-login.json`），**拍完才能改文件**。
  - 语言按该文件扩展名选；按 `q1_usersig_source` 选 `login-local-dev.md`（backend 当前不进入本流程）。
  - 确保文件顶部有 `imports.md` 的 import，已有的不重复；`BuildConfig` 与该文件不同包时补 import。
  - snippet 里的 `userId`：用户代码里已有当前登录 userID 变量就换成该变量；没有就换成字符串字面量 `"TODO_userId"`，并写 `pending_todos += {field: "login_userId", location: "<文件>:<行>", note: "把 TODO_userId 换成真实登录 userID"}`。
  - snippet 里的 `context`：换成该位置可用的 `Context`（`this` / `applicationContext` / `requireContext()` 等，按用户代码判断）。
  - 落地后审计，`--baseline` 用 `android-baseline-login.json`，`--output` 用 `.trtc-call/android-audit-login.json`，`--allow` 只列用户指定的那一个文件（结果处理规则同 Phase 4 的审计结果表；`matched` 才算通过，这里 `no-op` 说明没改成，要重新检查）。
  - 写 `dialog_patch_login = {status: applied, file, method}`。
- `manual-paste`：展示 snippet 与「放在哪里」的说明，写 `dialog_patch_login = {status: manual}`，`pending_todos += 登录调用未接入`。
- `skip`：写 `dialog_patch_login = {status: skipped}`，`pending_todos += 登录调用未接入`。

### 6.3 登录相关 API 告知（只告知，不 PATCH）

无论 6.2 选哪个分支，都**展示一次**，只用文字，**没有代码片段**，AI 不 PATCH、不追问位置。内容以 `integration-reference.md` 的「登出、冷启动、被踢」为准，逐项如实标注验证状态：

1. **登出 / 切换账号**：`LoginStore.shared.logout(CompletionHandler)`。签名已核对当前 SDK 的公开 API，**尚未运行验证登出流程**。登出后请把呼叫入口置灰。
2. **冷启动重新登录**：**我们没有在 Android 上验证过** SDK 是否会自动恢复登录。请你自己确认冷启动后已重新登录，否则可能收不到来电、呼叫失败。
3. **被踢下线 / UserSig 过期**：当前 AtomicX 登录路径的状态处理尚未验证，参考官方文档；不把旧 IM 监听写法当作已验证的 Call 登录流程。

写 `login_extra_api_told = true`，`pending_todos += {field: "login_restore_and_logout", location: "用户自选", note: "冷启动重新登录、登出/切换账号、被踢/UserSig 过期，按告知的 API 自行接入并自行验证"}`，`current_phase = phase7_3`。

---

## Phase 7 — 呼叫触发 + 跑起来

### 7.3 呼叫触发处接入（对话式 PATCH）

**硬约束**：呼叫**只能由用户点击触发**（通话按钮 / 联系人条目点击）。**禁止**放在登录成功回调、`onCreate`、`onResume`
等自动执行位置。原因见 `integration-reference.md`「何时可以呼叫」（在 Android 上不是为了避开某个已确认的错误，而是新版引擎下没有验证过，且自动呼叫不是用户想要的行为）。snippet 不带重试逻辑。

`AskUserQuestion`：`patch` / `manual-paste` / `skip`（同 6.2）。

- `patch`：问「点击呼叫的处理方法」所在文件与方法名；定位后若目标是登录回调 / `onCreate` / `onResume`，**拒绝**并让用户换成点击处理方法。
  按 `q3_media_type` 选 `calls-audio.md` / `calls-video.md`（`both` 默认 video，并告知可改成 `CallMediaType.Audio`）；语言按目标文件扩展名选。
  snippet 里的 `calleeUserId`：用户代码里已有被叫 userID 变量就换成该变量；没有就换成字符串字面量 `"TODO_callee_userId"`，
  并写 `pending_todos += {field: "callee_userId", location: "<文件>:<行>", note: "把 TODO_callee_userId 换成真实被叫 userID"}`。
  落地前后同样要快照与审计（基线 `android-baseline-call.json`，结果 `android-audit-call.json`），`--allow` 只列用户指定的那一个文件。
- 其余同 6.2。写 `dialog_patch_call_trigger`。

### 7.4 跑起来

分四步展示，然后 STOP 等用户反馈：

1. **确认核心登录与 Call 能力**（呼叫前必须告知）：两端先初始化 TUICallKit，再通过 `LoginStore.shared.login` 成功登录当前应用和账号；旧 `TUILogin` 的回调不能代替核心登录。到控制台核对该应用已开通 Call 能力；登录本身不等于套餐能力已齐全。
   原片段的旧登录路径测试曾返回 `-1002`，改用官方入口后本次手动语音发起成功（见 `integration-reference.md`）。遇到这个码先核对核心登录，再检查应用能力，不仅凭错误文本要求购买套餐，也不承诺开通就一定解决。
2. **自己填 SecretKey**：打开工程根目录的 `local.properties`，在 `call.secretKey=` 后面填入控制台里的 SecretKey（占位流程还要补 `call.sdkAppId`）。
   **不要加引号**，不要发给我，不要提交 git。贴日志前先删掉含 `secretKey` / `sig` 的行。
   **建议在 Android Studio 里填写**；若在 Cursor 等编辑器里填，填完立即关闭该文件的标签页，避免编辑器把当前打开的文件带进对话上下文。
   **填好后必须重新构建**（`BuildConfig` 在编译期写入，只重装旧 APK 不生效）。
3. 在 Android Studio 里 Sync 并运行 debug 构建。用户要求 AI 代跑或已授权构建时，在该授权范围内直接执行，不为同一次构建重复确认；需要新增宿主权限时按宿主机制处理。
   首次导入后若构建报 `Duplicate class`，把报错贴给我（先删含密钥的行），不要自己钉依赖版本。
4. 两台设备使用**同一个 SDKAppID、不同的 userID** 登录；被叫端保持前台，确认当前仍在线，不能只看之前的登录成功记录。点击呼叫时填写对方**登录用的 userID**，不是资料页昵称；核对并清理已有被叫列表，避免夹带其他账号。
   若 SDK 提示麦克风或相机授权，按提示操作。基线版本的完整运行时授权流程尚未验证；不要把旧版本的权限弹窗当作最新版已实测行为。

写 `active_flow = waiting-run-result`、`current_phase = phase7_5`，STOP。

### 7.5 运行结果分支

| 用户反馈 | 动作 |
|---|---|
| 已明确确认接听、双方有声音及正常挂断 | 按本工程实际测过的媒体类型记录结果；目标媒体均已确认时，写 `active_flow = playbook-done`，进 Phase 8。`q3_media_type = both` 但只测了一种时，保持 `waiting-run-result`，只补问另一种并 STOP；用户选择暂不测时，将未测项保留到 `pending_todos` 后收尾，不得标为通过。已确认的项目不重复询问 |
| 「跑通了」/「可以打电话了」，但仅确认编译、拨号或画面 | 只补问尚未确认的接听、双向声音或挂断结果；不重复已经回答的问题。未确认项保持待验证，不能把画面可见当作双向音频通过 |
| 已接通但无声 | 保持 `waiting-run-result`，按参考文档区分设备播放与通话音频问题；用户选择暂不复测时，将双向声音与挂断等尚未确认的项目追加到 `pending_todos`，按「先不跑了」收尾，不把猜测的设备原因写成已修复 |
| 「报错」/「崩溃」/ 贴日志 | 先提醒删含 `secretKey` / `sig` 行；按 `integration-reference.md` 的错误码速查逐条定位；**表里没有的错误码不凭记忆答**，路由到 `../../../../trtc-docs/SKILL.md`；仍无法定位则 STOP 让用户补信息 |
| 「先不跑了」 | 写 `active_flow = playbook-done`，进 Phase 8 |

常见定位（以 `integration-reference.md` 为准）：`-1002` → 先核对 `LoginStore` 核心登录与当前账号，再查该应用的 Call 能力；两者已确认仍报错则转 SDK 研发，不自行降级；更早实验中的 `-1001` 与本次是否同因没有证据；`6017` → 先读具体参数错误；只有包含 `get tinyid by userid failed` 等目标账号查找失败信息时，核对被叫登录 userID、当前应用和已添加名单，不能把所有 `6017` 都归为账号不存在；
`70009` → 先查 `local.properties` 里的 SecretKey 有没有加引号或首尾空格；登录失败且 SDKAppID 为 0 → 是不是 release 构建或没填 `call.sdkAppId`。

---

## Phase 8 — 收尾

根据本工程的用户反馈和运行证据总结已通过项，只列尚未确认的待办。`q3_media_type` 是接入目标，不是验收结果：只测语音不能说视频已通过；只看到画面不能说双向声音已通过。用户已确认的接听、画面、双向声音、挂断、首次授权或主被叫互换，如实说明已通过，不再统一写成“完整通话未验证”。未运行、仅编译或用户跳过的项目仍明确标为待验证。

**AI 说**：

> 本次接入步骤已处理。<按实际结果说明：用户已确认跑通 / 尚未运行 / 仍有待办，不把「先不跑」或手动跳过当作运行成功。>
>
> **本次接入范围是「App 在前台」时的来电。** <按已确认结果说明已通过的语音 / 视频项目，以及尚待验证的项目；已完成完整通话时明确确认，不再声称未验证。>
> 后台、锁屏、App 被杀时能否收到来电，我没有验证过，不能当作能力承诺。离线推送（FCM / 厂商通道）目前还没有引导式接入，可以先看官方文档。
>
> 另外几点（需要你自己加和验证）：
> - 冷启动、登出 / 切换账号、被踢 / UserSig 过期后的处理：见上面给你的说明，尚未完成这些恢复流程的运行验收
> - 通话组件源码位于 `atomic_x/` 和 `call/tuicallkit-kt/`。如需定制，可以进一步说明需求；升级前需要核对版本差异并保留本地改动。当前 Skill 尚未提供自动升级和定制代码合并流程
> - 发布前确认 Release 包里没有 SecretKey：调试凭证只在 debug 构建里，release 构建里本地调试登录会失败，UserSig 要由你的后端签发
> - 基线版本合并后的 Manifest 中，camera 与 microphone 的 `uses-feature` 均为 `required="false"`，无需为纯语音场景重复修改；升级 SDK 后要重新核对，Google Play 上架结果尚未验证
>
> 还有这些待办：<展示 pending_todos>
>
> 还想加什么？

可选微调默认与 iOS 相同：解释用途、给出已核对的 API 和操作说明，不默认开启或修改。昵称头像、悬浮窗、来电横幅、静音模式的 API 清单见
`integration-reference.md` 的「可选微调 API」；保留各项真实验证状态，不把 API 存在说成已完成接入。

用户问自定义铃声时，Read `playbooks/custom-ringtone.md`，说明音频文件准备、本地路径、设置位置和验收方法，不能只回复「尚不支持」。
用户明确要求帮忙实现，且工程已有可访问的音频 File 和可定位的配置方法时，可按该文档展示最小改动、确认后接入；缺少文件或位置时先给步骤并记录待办，不编造路径、下载音频或修改 SDK 源码。不得将应用铃声设置说成已接入后台/离线推送。

用户选择「暂时就这些」→ 写 `status = completed`，结束。

---

## 不得做的事（本 flow 汇总）

- 要求用户在对话里发送 SecretKey；复述、使用或写入任何用户贴出的疑似 SecretKey。
- Read `local.properties`（用户可能已填 SecretKey）；同理不 Read `*.properties`、`secrets.*`、`.env`、`GenerateTestUserSig*`。
- 把 SecretKey 注入 release 构建；把凭证写进 `BuildConfig` 之外的会被提交的文件。
- 把 `calls` 放进登录成功回调、`onCreate`、`onResume`。
- 为冷启动恢复登录、登出、被踢处理做 PATCH（只告知）。
- 把前台结果推广成后台 / 锁屏 / 被杀来电已验证；没有本工程对应的运行证据或用户确认，就声称视频通话或完整呼叫已验证。
- 覆盖用户已有的 `atomic_x/`、`call/` 目录；改 `gradle-wrapper.properties`、版本目录、签名文件；升降级用户的 AGP / Kotlin / Gradle；钉依赖版本来「修」冲突。
- 新增 Activity / 布局 / 导航，或设计登录页、呼叫界面。
- 对用户说内部术语（playbook / snippet / session 字段名 / 脚本名），用「我先给你看改动」「我先检查一下代码」这类说法。
