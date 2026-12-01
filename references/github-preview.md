# GitHub API 渲染预览

用户要求查看 README 版式或“真实 GitHub 效果”时，优先使用此流程，而不是制作无法在 GitHub 实现的 HTML/CSS 设计稿。

## 使用

先区分**原版查看**与**候选稿设计**。个人主页请求先执行 [profile-readme.md](profile-readme.md) 的同名仓库检查，不能拿本地工程或之前生成稿代替线上内容。

### 原版查看（用户只说查看/预览时默认）

仓库与默认分支根目录文件验证成功后，使用相同 Contents API 路径和 `ref`，通过 `Accept: application/vnd.github.html+json` 获取 GitHub 渲染的原版 HTML；也可使用 `/readme` 端点，但需先验证根目录路径。保留独立原文文件及 SHA，HTML 正文不删节、不重新写作。不经本地静态校验器“修好原文”后再冒充原版。

把返回片段放入带官方 CSS 的本地容器（可复用 `preview_github.py` 的 `official_styles` / `build_page` 辅助函数），标注“线上原版 / 仓库 / 分支 / 路径 / SHA / 本地展示”。README HTML 响应仅用于本地渲染，不执行其脚本。相对资源仍需检查；不要改原文，必要时在预览副本处理资源并注明。

原版和候选版使用不同文件名/URL，并在页面顶部标清来源。打开后核实实际 URL 和正文；工具仅返回 queued 时不可声称已切换成功，应给用户实际预览路径或刷新方式。

### 候选稿设计（仅用户要求生成/优化时）

1. 生成独立候选 Markdown，使用 GitHub 兼容语法；保留原 README，不需要创建管理区块。明确告知：候选全文将发送给 github.com 的 Markdown API，预览不是发布。不要发送私有资料；用户要求预览不代表授权采集私有仓库。
2. 校验候选文件；核查图片/链接。相对路径不会被本脚本改写，应按真实目标仓库、分支与文件位置生成已验证的公开绝对地址（不要凭空假设 main）。API 的 `context` 用于仓库相关引用，不是本地资源的挂载目录。
3. HTML 优先候选稿按 [github-html-layout.md](github-html-layout.md) 核对 API **过滤后的** 标签与属性：用户 CSS 被删除不是预览器故障；平台新增的图片 `style`、代码类名、主题包装和锚点前缀不是可复制的作者接口。API 保留原生属性也不能代替手机和主题视觉验收。
4. 确认已有 `gh` 授权；不自动安装或启动登录。显式传入已确认的目标 `OWNER/REPO`：

```bash
python3 scripts/preview_github.py \
  --file /absolute/README.candidate.md \
  --repo OWNER/REPO \
  --output-dir /absolute/new-preview-directory \
  --theme light
```

输出目录必须尚不存在，避免覆盖之前的预览。`--theme dark` 生成深色版。脚本仅使用 Python 标准库和已登录的 gh，固定调用 github.com，不支持 GitHub Enterprise。

## 产物与展示

- `index.html`：API 渲染正文 + GitHub 官方样式的本地预览。
- `github-rendered.html`：API 返回的正文片段，不是独立页面。
- `github-style-*.css`：从 GitHub 公共首页发现并下载的官方核心 CSS，不抓取目标仓库页面或私有内容。
- `preview.json`：渲染来源、主题、样式来源与警告；不保存 Token 或原始 Markdown 请求。

检查命令是否成功及 `warnings`。样式发现或下载失败时保留已渲染正文，但页面显示降级提示，不能声称视觉效果已验证。API 失败直接停止，不静默改用本地 Markdown 引擎，不自动重试。

优先用可用的应用内文件/浏览器预览工具打开 `index.html`。若需 HTTP，在该专用产物目录启动仅监听回环地址的服务器，不要服务整个工程或家目录：

```bash
python3 -m http.server 8766 --bind 127.0.0.1 --directory /absolute/new-preview-directory
```

打开 `http://127.0.0.1:8766/index.html`；端口占用时选其他空闲端口，不停止未知进程。预览结束按需停止本次启动的服务。

## 必须说明的边界

称为 **“GitHub API 渲染 + 官方 CSS 的本地预览”**，不能称为 GitHub 在线预览、已发布页面或完全一致的截图：

- 候选 Markdown 由 GitHub 的 `POST /markdown` 接口以 `gfm` 模式转换；原版可由 Contents/README API 的 HTML 响应提供。外层容器是本地组装。
- 官方 CSS 会变化；样式下载成功也不等于浏览器视觉验收通过。
- 个人主页容器宽度、设备、主题、图片可用性与 GitHub 页面增强可能不同；Mermaid 等不在本预览保证范围内。
- 外部 HTTPS 图片打开时会产生请求；CSP 禁用脚本、表单及连接，不执行 README 内嵌代码。相对资源不映射到本地工程。
- 预览只写新产物目录，不修改源 README、仓库文件、Git 配置，不创建提交或推送。发布仍走独立确认流程。

官方接口依据：https://docs.github.com/en/rest/markdown/markdown
