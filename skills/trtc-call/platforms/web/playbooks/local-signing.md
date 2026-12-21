# 本地测试签名（Vue 3 / React 18，Vite 开发模式）

必须执行 [接入流程](../flows/basic-call.md) 的三项强制规则：选择时直接警告、调试页常驻提示、收尾逐条展示上线前清单。

仅适用于本机、专用测试应用。确认用户选择本地调试后，先预览依赖、路径、端口和业务入口。生产及正式账号使用经过业务鉴权的后端，不在浏览器签名。无需让用户把密钥或 UserSig 发给 AI。

1. 在目标子项目以开发依赖安装 `tls-sig-api-v2@1.0.2`。沿用现有包管理器。非 Vite 项目复用已有后端，或指导用户通过本地临时 UserSig 提供 getIdentity，不擅自改造构建工具。
2. 在仓库及静态服务根目录之外选择独立的私有路径，如用户主目录下的 `.trtc-call/<项目名>/call-test.local.json`。首次创建目录权限 700、文件 600，用已收集的数字 SDKAppID 替换 0。已存在则不读取、不覆盖。用户只需在本地填写一次 secretKey，保留默认 ID 或自行修改。若不使用密钥，保留空串，逐个填写已签发的 userSig。密钥非空时优先使用本地签发，每次登录有效期 1 小时。三方使用不同 ID。

```json
{
  "SDKAppID": 0,
  "secretKey": "",
  "users": {
    "A": {"userID":"call_a","userSig":""},
    "B": {"userID":"call_b","userSig":""},
    "C": {"userID":"call_c","userSig":""}
  }
}
```

3. 以下片段放入应用根的 `call-test-plugin.mjs`。仅在 Vite 配置中导入 localCallTest，合并到已有 plugins 数组，传入上述文件绝对路径。用 Node 的 homedir 和 join 构造，不把文件内容注入 define、VITE_*、public 或 src。不要启用公网监听或隧道。检查端口冲突，按需同步修改端口映射和说明。

```js
import { readFileSync } from 'node:fs'
import tls from 'tls-sig-api-v2'

// Only import from vite.config, never from browser code.
export function localCallTest(file) {
  const role = process.env.CALL_ROLE || 'A'
  if (!['A', 'B', 'C'].includes(role)) throw Error('Invalid CALL_ROLE')
  const port = { A: 5173, B: 5174, C: 5175 }[role]
  return {
    name: 'local-call-test',
    apply: 'serve',
    config() {
      return { server: { host: '127.0.0.1', port, strictPort: true, cors: false } }
    },
    configureServer(server) {
      if (server.config.server.host !== '127.0.0.1') throw Error('Use loopback only')
      server.middlewares.use('/__local_identity', (req, res) => {
        res.setHeader('Cache-Control', 'no-store')
        if (req.method !== 'GET' || req.headers.host !== '127.0.0.1:' + port ||
            req.headers['x-call-test'] !== '1' || req.headers['sec-fetch-site'] !== 'same-origin') {
          res.writeHead(403).end()
          return
        }
        try {
          const { SDKAppID, secretKey, users } = JSON.parse(readFileSync(file, 'utf8'))
          const userID = users[role].userID.trim()
          if (!Number.isSafeInteger(SDKAppID) || SDKAppID <= 0 || !userID) throw Error()
          const key = secretKey?.trim()
          const userSig = key
            ? new tls.Api(SDKAppID, key).genSig(userID, 3600)
            : users[role].userSig?.trim()
          if (!userSig) throw Error()
          res.setHeader('Content-Type', 'application/json')
          res.end(JSON.stringify({ SDKAppID, userID, userSig }))
        } catch {
          res.writeHead(503).end()
        }
      })
    }
  }
}
```

4. 调试面板传入下列 getIdentity。每个端口只为对应的当前账号返回身份，切勿从请求参数读取任意待签发 ID。不要打印响应。业务系统已有登录接口时直接使用业务身份。

```ts
async function getIdentity() {
  const result = await fetch('/__local_identity', { cache: 'no-store', headers: { 'X-Call-Test': '1' } })
  if (!result.ok) throw Error('请检查本地测试身份配置')
  return result.json()
}
```

5. 先读 dev 脚本及 Vite 配置，确认已注册上述插件、无额外监听或外发，且采用默认端口。本地安装了 Vite 且 dev 脚本为 vite 时可从 Web 平台目录执行 `python3 -B tools/web_start.py "<子应用>" --group`，一次启动三个客户端。单呼省略 --group 只启 A/B。Ctrl+C 一起停止。自定义脚本或非默认端口沿用项目自己的启动方式。

手动启动时，在需要的两个或三个终端分别设置 CALL_ROLE=A、B、C 后启动 Vite，例如 macOS 执行 `CALL_ROLE=B npm run dev`。不传额外 host 或 port。浏览器用 127.0.0.1 的 5173、5174、5175 端口，各自登录。A 拨 call_b 测单呼，拨 call_b,call_c 测群呼。若已修改 ID 请用真实配置的对应值。结束后停止服务。上线前移除调试入口并验证生产构建不含凭证与签名库。

依据：[TRTC Web 测试示例](https://github.com/LiteAVSDK/TRTC_Web/blob/main/quick-demo-js/js/libs/generateTestUserSig.js) 和 [腾讯 Node.js 签名库](https://github.com/tencentyun/tls-sig-api-v2-node)。保留按 userID 签名的方式，密钥只在开发服务进程内使用。
