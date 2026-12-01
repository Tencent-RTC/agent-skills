# platforms/android/ROUTER.md — Android 原生 Call 路由

> **调用入口**：`trtc-call/SKILL.md` 在 Step 0 命中 Android 原生工程，或 Step 1 读到 session `platform = android` 时 Read 本文件。
> 本文件**只做路由**，具体流程在 `flows/basic-call.md`。
>
> **本文件不是独立 skill**：没有 frontmatter，不得被当作 skill 入口单独触发。

**路径解析**：`<trtc-call skill 目录>` 同 `trtc-call/SKILL.md`；本目录 = `<trtc-call skill 目录>/platforms/android/`。

**当前 Android 范围**：只有 `embed-in-app` 形态的基础接入（导入 `atomic_x` + `tuicallkit-kt` 源码模块 / Manifest 与混淆 / 本地调试凭证 / 登录 / 呼叫）。
**不支持**：demo-experience、P1 slice（来电横幅与悬浮窗 / 呼叫观察 / 设备控制 / 群呼等）、离线推送（FCM / 厂商通道）、与 Chat 联动、Compose 专属适配。
用户要这些时，如实告知"本 Skill 暂未提供这部分的 Android 引导式接入"，不要说成 Android SDK 不支持；不得照搬 Flutter 的 slice 文档。
基础接入后的微调默认对齐 iOS，提供 API 和操作指引；自定义铃声另有 `playbooks/custom-ringtone.md`，允许用户明确要求后，在文件和位置均已确定时做最小辅助修改，不代表已开放其它 P1 slice。

---

## 路由表

读 `{project_root}/.trtc-session.yaml`：

| session 状态 | 动作 |
|---|---|
| 文件不存在（`read` 报错或 exit 1/2），或 `status ∉ {active, completed}` | **文件不存在时先创建**：`python3 "<当前 trtc skill 目录>/tools/session.py" create --project-root "<用户项目根目录>" --product call --platform android --intent integrate-scenario`；然后写 `product = call`、`platform = android`、`form = embed-in-app`、`active_flow = basic-call`、`current_phase = phaseA`，Read `flows/basic-call.md` §Phase A，STOP |
| `status = active` 且 `active_flow` 为空（根分发器刚收集完 SDKAppID、还没进入任何 flow） | **不 reset，保留已有的 `sdkappid` 等字段**：写 `product = call`、`platform = android`、`form = embed-in-app`、`active_flow = basic-call`、`current_phase = phaseA`，Read `flows/basic-call.md` §Phase A，STOP |
| `status = active` 且 `active_flow = basic-call` | Read `flows/basic-call.md`，按 `current_phase` 续接（续接表随 flow 一并定义） |
| `status = active` 且 `active_flow ∈ {waiting-run-result, troubleshoot}` | Read `flows/basic-call.md` 的运行结果分支，STOP（Android 没有独立 troubleshoot flow，排查走 `playbooks/integration-reference.md` 的错误码速查） |
| `status = active` 且 `active_flow = playbook-done`，或 `status = completed` | Read `flows/basic-call.md` 的收尾与微调菜单，STOP |
| `status = active` 且 `active_flow ∈ {demo-experience, slice-adding}` | 告知"Android 的体验 demo 与追加能力（悬浮窗、群呼、设备控制、离线推送等）目前还没有引导式支持，可以先看官方文档"，路由到 `../../../trtc-docs/SKILL.md`，STOP（**不改 session**，避免把没集成过的工程标成已完成） |
| `status = active` 且 `active_flow` 非空、但不在以上已知值 | 告知"上次集成进度遇到了一点异常，我来帮你重置一下重新开始"；先记下当前 `sdkappid`，执行 `python3 "<当前 trtc skill 目录>/tools/session.py" reset --project-root "<用户项目根目录>"`，再按第一行处理，并把记下的 `sdkappid` 写回（让用户不必重新输入） |

> 本文件和 `flows/basic-call.md` 里所有 `tools.session` 命令都要带 `--project-root "<用户项目根目录>"`（与 `trtc/SKILL.md` 的 Session 例外一致），避免 session 被写到 skill 安装目录。
>
> `create` 之后检查它输出的 `path:`，必须等于 `<用户项目根目录>/.trtc-session.yaml`；不等于时**停下**，告知用户 session 会写到别处（给出该路径），建议先在工程目录 `git init` 或确认项目根后再来，不要继续；同一次集成内 `--project-root` 必须保持不变。
>
> **用户项目根目录**：Android 工程的根是含 `settings.gradle(.kts)` 的那一层，不是 `app/`。用户在 `app/` 子目录里打开时，先让用户切换到上一层。

---

## 意图

Android 目前只处理"接入 / 集成通话"类意图。用户问的是 API、错误码、文档类问题（没有要改项目的意思），先看 `playbooks/integration-reference.md` 能否回答，
回答不了的路由到 `../../../trtc-docs/SKILL.md`；排障类问题（带报错码或日志）同样走 `playbooks/integration-reference.md` 的错误码速查，表里没有的走 `trtc-docs`。

---

## 不得做的事

- 把 Flutter 的 `flows/basic-call.md`、`playbooks/`、`templates/` 用于 Android 原生工程。
- 把 `platforms/ios/` 下的任何文件用于 Android 工程。
- 在没有读 `playbooks/integration-reference.md` 的情况下凭记忆回答 Android 的 API、错误码、版本、权限问题（回答不了的走 `trtc-docs`，不要凭记忆答）。
- 要求用户在对话里发送 SecretKey。
