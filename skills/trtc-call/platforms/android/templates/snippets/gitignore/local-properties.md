---
source_repo: Tencent-RTC/TUIKit_Android
baseline_commit: f8cba855b7ec5f5c535006f68b0b42feb996cb62
source_file: skill-authored (防止凭证文件被提交)
source_anchor: "local.properties"
sdk_version: n/a
verified_at: 2026-11-23
verified: file content only
---

追加到工程根目录的 `.gitignore`（已含 `local.properties` 这一行，或含能匹配它的规则如 `*.properties`，就跳过；没有 `.gitignore` 就新建）。SecretKey 会写在这个文件里，必须保证它不被提交。

```
local.properties
```

工程不是 git 仓库时，仍然追加这一行（以后 `git init` 时会生效），并告知用户该文件里有密钥，不要打包或上传。

另外，`.trtc-call/`（探测与审计输出，不含任何凭证）和 `.trtc-session.yaml` 是工具的工作文件，不是工程的一部分，用户不想提交时可以自行加入 `.gitignore`；这里不替用户加。
