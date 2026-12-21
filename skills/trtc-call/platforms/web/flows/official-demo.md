# 在独立目录运行官方 Web Demo

用户想体验官方界面时，实际运行[TRTC Web · Run the Demo](https://trtc.io/document/60415?platform=web&product=call) 对应的官方示例。不要用 CallPanel、内部联调页或自制页面替代。不修改业务仓库、依赖、登录、路由或原集成会话。

1. 向用户展示上面的 trtc.io 文档链接，先读当前文档，按用户已选的 Vue 3 或 React 选择示例，未指定且有多个选项时询问。检查 Node 环境，在业务仓库外使用独立目录。按文档获取 [TUICallKit](https://github.com/Tencent-RTC/TUICallKit)；核实实际目录、README、锁文件及 scripts。文档示例为 Web/basic-vue3 或 Web/basic-react。路径变化时以对应版本官方说明为准，不猜路径，不覆盖已有工作。
2. 按文档安装依赖。配置前确认是否有可用的测试应用及 SDKAppID。未知时先询问。尚未创建应用时执行[控制台指引](console.md)，等待用户准备好应用。已有凭据时复用，不重复索取。配置前执行[测试签名三项规则](basic-call.md)。沿用官方 UI 和通话流程，仅在隔离副本适配安全测试身份和常驻提示。若示例要求前端内置 SecretKey，改用[本机签发](../playbooks/local-signing.md)或已签发的临时 UserSig，绑定当前登录 ID。不得向用户索取明文密钥、写入前端或提交凭据。无法安全适配时说明具体阻塞，不绕过警告。
3. 按实际脚本启动（文档示例 npm run dev），默认仅本机访问。用浏览器打开真实地址，核对官方登录页、提示及报错。交付可访问地址、启动和停止方法。缺少凭据时说明如何在本地填写并在配置后续跑，不能把下载或编译视为跑通。
4. 使用同一应用的不同账号核对登录、发起、接听、双向媒体与挂断。只报告已验证的步骤，区分页面已启动和真实互通。需要多人时先核对该版本示例是否有群呼入口。收尾展示三项上线前清单。如需转入业务项目，重新确认登录和呼叫位置。

## 验证过的本地适配步骤

- 核对 package.json 和安装后的版本。官方 basic-react 可能使用 React 19，不得把它当作 React 18 验收。用户要求 18 时在独立副本使用 react 和 react-dom 18.3.1 及对应的类型包，保留官方版本对照。不要改变业务接入的框架范围。
- 两套示例的 Vite 配置均可按本机签发手册加入仅开发服务器生效的插件。各端使用独立端口及其绑定的 ID。在示例 index.html 的应用根外添加可见常驻警告，登录后仍可见。关闭示例 VConsole 和可选统计，不序列化 userInfo、签名或错误原文到日志、URL、二维码和统计事件。
- Vue 检查 src/pages/Login/useLogin.ts；React 同时检查 src/pages/Login/PC/Login.tsx 和 H5/LoginH5.tsx。保留原输入校验、Chat 实例、TUICallKitAPI.init 和导航。将 genTestUserSig 及紧随的 SecretKey 必填判断一起替换成异步 getIdentity()，校验返回 SDKAppID、userSig 非空且 userID 与当前输入完全一致，不匹配时停止登录并提示对应端口的账号。移除前端模拟签名导入、密钥赋值及要求填前端密钥的 ConfigCheckTips。不要通过伪造 SecretKey 绕过检查。
- 浏览器确认登录后能进入 1v1 和群呼选择页。两端同一测试应用不同账号，一端发起，另一端接听，核实有双向音频及可见视频，挂断。签名接口只在回环地址运行，不将示例暴露到公网。
