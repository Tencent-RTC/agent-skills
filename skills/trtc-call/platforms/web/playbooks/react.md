# React 18 接入手册

样板构建组合为 `@trtc/calls-uikit-react@4.6.0`。先核对当前包和类型，版本冲突时保留现有依赖并说明差异，不自动降级。新项目使用与锁文件一致的包管理器，例如 npm install @trtc/calls-uikit-react@4.6.0。参考[官方快速接入](https://trtc.io/document/58484?platform=web&product=call)。

- 从 createRoot 找到 App.tsx，在路由区域外挂载。不要在 render 中 init。StrictMode 下避免 effect 重复登录，复用业务登录成功事件，订阅必须清理。
- [服务片段](../templates/snippets/react/call.md) 中 login 接收已签发的当前账号，logout 调用 destroyed。单人及多人使用同一 calls 入口。两个发布包的 ICallsParams.chatGroupID 类型可选，实际服务需按目标应用实测。
- [面板示例](../templates/snippets/react/panel.md) 仅用于用户明确选择的 quick-test，缺少入口时先按接入流程确认位置（本地测试即使只复用部分片段也必须保留登录区域的常驻警告），要求宿主传入 getIdentity。已有业务登录或按钮时仅提取必要逻辑。将手输列表换为选中的业务用户 ID，按需保留语音或视频。全局组件与按钮可以分离，不能重复挂载。
- 片段已通过类型检查与构建，样板互通不代表用户项目已通过，须在目标项目验证。

- 通话组件需要明确可用的宽高。独立测试页保留模板的固定定位和视口尺寸，避免依赖高度为 auto 的父节点。已有自定义布局时检查实际通话区域，呼叫中和接通后容器与媒体层都必须有非零宽高，空闲时不能遮挡页面。
