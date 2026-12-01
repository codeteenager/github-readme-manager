# GitHub README Manager

一个面向 OpenClaw / Agent Skills 的 README 专用 skill，支持项目和个人主页的证据采集、设计、优化、管理区块同步及人工确认发布。当前代理完成写作，Python 3.10+ 标准库负责安全操作；无需 MCP 或模型 API Key。

## 使用

将本目录放到目标运行环境的 skills 目录，或直接让代理读取本项目的 `SKILL.md`。本工程不会自动安装到全局目录。

- “用 github-readme-manager 预览当前项目 README”
- “检查 GitHub 授权，然后生成我的个人主页 README 预览”
- “只更新 README 的自动管理区域，保留其他内容”
- “通过 GitHub API 渲染 README，用官方样式查看版式预览”
- “先检查我的个人主页仓库，有则读取原版，没有则给出并确认创建流程”

```bash
python3 scripts/github_auth.py
python3 scripts/github_auth.py --login
python3 scripts/analyze_project.py --path /absolute/project --output /tmp/project-evidence.json
python3 scripts/github_snapshot.py --scope account --output /tmp/profile-evidence.json
python3 scripts/update_readme.py --file README.md --content-file /tmp/generated.md --mode preview
python3 scripts/validate_readme.py --file README.md
python3 scripts/preview_github.py --file /absolute/README.candidate.md --repo OWNER/REPO --output-dir /absolute/new-preview-directory
python3 -m unittest discover -s tests -v
```

GitHub 访问需要已授权 gh 或用户配置 Token；本地分析不需要授权。登录启动后用户亲自完成浏览器确认。Python 脚本不生成虚构文案；代理依据数据选择风格和写作。

个人主页默认流程：验证账号 → 查询同名公开仓库 → 读取默认分支根目录 `README.md` → 直接显示原版；只有生成/优化请求才另存候选稿。仓库确实缺失时说明 Public 可见性和初始化提交，取得确认后创建个人同名仓库并添加默认 README，再重新读取验收。访问失败、私有仓库、缺 README 分别处理，不误判为需要建仓。CLI 与网页详细步骤见 `references/profile-readme.md`。

个人主页生成/优化遵循 `references/github-markdown-rules.md`：官方主页展示条件、GFM 常用语法、表格、链接与图片、脚注与提示块、折叠区块及 HTML 安全过滤边界；文档明确区分官方要求和本 skill 的排版建议，并在 `references/profile-readme.md` 中接入编写与验收流程。

版式预览将候选 Markdown 发给 GitHub `POST /markdown` 接口，以 `gfm` 模式转换，再加载官方核心 CSS。生成的 `index.html` 是本地预览而非 GitHub 在线页面，不修改原 README、不发布。支持 `--theme light|dark`；样式下载失败会明确警告，不回退成冒充真实效果的自定义设计稿。相对资源、Mermaid、页面容器与线上效果可能不同，详见 `references/github-preview.md`。

## 安全约束

默认 preview，无标记时需授权 `--allow-create`。update/sync/optimize 写入需确认参数及预览 hash；rewrite 另需全文重写同意。区块外字节保留、备份、原子写入；脚本拒绝标记异常和常见敏感内容。发布仅处理已跟踪 README，要求空索引、无既有未发布提交，commit/push 各自确认。仅经独立确认可创建授权用户的同名公开个人主页仓库及默认 README；不提供其他建仓、PR/Issue/Actions 管理或定时任务。

Markdown 校验是保守静态检查，不保证所有 GitHub Markdown 语法或内容事实；远程 URL 由代理另行验证。账号数据带分页/归因截断说明，私有数据默认排除，授权后只匿名统计。

## 文件结构

- `SKILL.md`：统一入口及确认流程
- `references/`：分析、设计、主页、写作、授权和安全规则
- `templates/`：可调整的项目/主页结构
- `scripts/`：授权、采集、本地分析、校验、更新和发布
- `tests/`：离线边界测试，不接触实际 GitHub 账号

## 第三方来源

`account_evidence.py` 改编自 [wuisabel-gif/readme-auto-update](https://github.com/wuisabel-gif/readme-auto-update)，MIT 许可见 `THIRD_PARTY_LICENSE.txt`。其余实现为本工程新增；不擅自替用户指定项目总体 License。
