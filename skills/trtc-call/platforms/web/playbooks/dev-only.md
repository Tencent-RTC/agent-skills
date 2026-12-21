# 临时面板只在开发环境加载

Vite 项目先确认宿主插入点。保留原有业务入口，将面板、调试样式、getIdentity 和临时登录逻辑全部放进独立模块。不要在生产入口静态导入它们。只在用户确认的临时入口追加以下代码，使用专用容器，不能替换业务根。TypeScript 使用宿主已有 vite/client 声明。已有全局 TUICallKit 时去掉临时面板里的重复挂载。卸载前清理测试会话。

```ts
if (import.meta.env.DEV && !document.getElementById('trtc-quick-test-root')) {
  const root = document.createElement('div')
  root.id = 'trtc-quick-test-root'
  document.body.appendChild(root)
  void import('./mount-test').then(({ mountTest }) => mountTest(root))
}
```

同目录新建 mount-test.ts（React 为 mount-test.tsx），按[本机签发](local-signing.md)在该模块内定义 getIdentity，复制所选框架的挂载片段。已有应用上下文依赖时改用宿主的开发路由和懒加载，保留相同的开发条件。

Vue 3

```ts
import { createApp } from 'vue'
import CallPanel from './CallPanel.vue'
export function mountTest(root: HTMLElement) {
  createApp(CallPanel, { getIdentity }).mount(root)
}
```

React 18

```tsx
import { createRoot } from 'react-dom/client'
import CallPanel from './CallPanel'
export function mountTest(root: HTMLElement) {
  createRoot(root).render(<CallPanel getIdentity={getIdentity} />)
}
```

非 Vite 工程使用实际构建器的编译期开发常量和按需导入。不能证明生产构建剔除时仅在独立副本验证。用真实生产构建执行 web_dist.py 检查客户端输出，浏览器确认业务页面仍可用、无调试入口和身份请求。扫描通过仅表示没有命中已知特征，不能替代凭据和部署配置审查。
