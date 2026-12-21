# Call Web · 平台路由

## 先判断目标

- “想看看你们的 Demo”“帮我跑通官方 Web 通话示例”走[官方 Demo](flows/official-demo.md)，到此停止业务分派。无需宿主项目，不进入下方探测或恢复。只问文档交给 trtc-docs。
- “给我的项目加多人通话”“在我的 demo 项目里接入”走下方业务接入。仅要求本地测试不代表选择新建页面。
- 两种意图无法区分时先问“你想先独立运行官方 Demo，还是把通话加到当前项目？”两者都要时先独立体验，再回到业务接入确认位置，不将示例覆盖到项目。

## 业务接入

单呼和独立群呼都走 [basic-call](flows/basic-call.md)。咨询、API 查询交给 trtc-docs。Vue 2、React 19、原生 JS、TUIChat 聊天页联动暂不自动修改，说明引导范围并转文档。不要推断为 SDK 不支持。

1. 先从当前技能目录执行 `python3 -B tools/web_probe.py <宿主目录>`。选择真实子项目，保留已有移动端会话。候选不唯一必须让用户选路径后重新探测。unsupported、unknown、ambiguous 时停止写入。探测通过后才创建或更新会话。
2. 使用 trtc 根目录的 session 工具，所有命令都带 `--project-root "<宿主根目录>"`。沿用 Root 的项目根，若选定子应用仅将相对路径保存至 flow_state，不能把会话放在技能目录。已有其他产品或平台进度时先澄清，不自动覆盖或 reset。
3. 无会话时在 trtc 根执行 `python3 -m tools.session create --project-root "<宿主根目录>" --product call --platform web --intent integrate-scenario`。已有 Root 收集的 SDKAppID 时保留，不重复询问。缺少时回到 Root 的 collect-sdkappid。
4. 初次进入写 product=call、platform=web、form=embed-in-app、active_flow=basic-call、current_phase=inspect。已有 basic-call 按 current_phase 恢复。待运行结果或排障走 verify。completed 时先核验现状，只做用户提出的增量，如从单呼追加群呼，重新进入 inspect。未知状态保留现场并询问，不重置。
5. 每次写入先 `python3 -m tools.session read --project-root "<宿主根目录>" --field state_version`，从 YAML 输出 state_version: N 提取整数 N，再以 `python3 -m tools.session write-batch --project-root "<宿主根目录>" --updates '<JSON>' --expected-version N` 合并写入。冲突重读合并重试一次。禁止把密钥、签名或联系人值放入 session。

首次接入、恢复、追加能力和收尾均须遵守 [本地测试签名的三项强制规则](flows/basic-call.md)。跳转 verify 或 finish 时同样适用。

此后只使用本平台文件。Web 分流完成即结束 Call 的 Flutter 分派。
