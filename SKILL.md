---
name: github-readme-manager
display_name: GitHub README 管理器
display_name_en: GitHub README Manager
description: Design, generate, optimize and safely synchronize project or GitHub profile READMEs. Check and read existing profile repositories first, guide confirmed profile repository creation when absent, and offer GitHub API-rendered previews and explicitly confirmed README-only publishing; not general GitHub management.
description_zh: 设计、生成、优化并安全同步项目或个人主页的 GitHub README，支持证据采集、渲染预览与人工确认发布。
description_en: Design, generate, optimize and safely synchronize GitHub READMEs for projects or profiles, with evidence collection, rendered previews and human-confirmed publication.
examples_zh:
- "为我生成个人主页 README 并预览版式"
- "优化当前项目 README 的排版布局"
- "只更新 README 的自动管理区域，保留其他内容"
examples_en:
- "Generate a profile README for me and preview the layout"
- "Optimize the current project README layout"
- "Update only the managed section of the README, keeping the rest"
version: 1.0.0
author: "Jacob"
---

# GitHub README Manager

用于 OpenClaw 或兼容 Agent Skills 的运行环境。当前代理负责分析与写作；Python 脚本处理确定性操作，不需要模型 API Key、新 Agent 或 MCP 服务。

## 范围与模式

先确定目标：本地项目、`OWNER/REPO` 项目或 `USERNAME/USERNAME` 个人主页。未指定账号时验证当前授权账号，不能从本地用户名或例子猜测。

| 模式 | 行为 |
|---|---|
| preview（默认） | 查看请求直接读取原版；生成/优化请求另存候选稿和 Diff，不改目标 |
| visual preview | 原版优先获取 GitHub 返回的 HTML；候选稿调用 Markdown API，本地展示，不发布 |
| profile setup | 检查个人同名仓库；缺失时说明流程，取得公开建仓及初始化授权后创建 |
| update / sync | 只修改确认过的管理区块 |
| optimize | 改善内容和布局，仍只修改管理区块；全文修改转 rewrite |
| rewrite | 用户单独同意全文重写，再预览、确认写入 |
| publish | README 专用提交；commit 和 push 分别确认 |

不管理 Issue、PR、Actions、删除仓库或提交其他代码。仅在个人主页流程中经确认创建当前授权用户的同名公开仓库，不提供通用建仓功能。不自行添加定时任务。“自动更新”指重新采集后同步区块，不代表无人值守推送。

## 授权

需要 GitHub 数据时读取 [github-access.md](references/github-access.md)。

```bash
python3 scripts/github_auth.py
# 仅当用户要求或同意登录时执行，使用交互终端：
python3 scripts/github_auth.py --login
```

缺少 `gh` 时说明安装方式，不擅自安装。登录/验证码由用户完成。环境 Token 也是可选采集凭据，但不在聊天索取、打印或保存 Token。浏览器网页登录不等于 CLI 授权。

## 项目 README

1. 先读取现有 README 和 Git 状态，再读 [project-analysis.md](references/project-analysis.md)。
2. 本地运行 `python3 scripts/analyze_project.py --path /absolute/project --output /tmp/project-evidence.json`；远程运行 `python3 scripts/github_snapshot.py --scope repository --repo OWNER/REPO --output /tmp/repository-evidence.json`。缺失 README 或 API 失败需说明，不能写成“没有项目功能”。
3. 清单只提供 manifest 依据，按需读取核心代码和文档以验证能力、安装命令、部署和 License。不要运行项目依赖安装或项目脚本，除非用户另行授权。
4. 读取 [readme-styles.md](references/readme-styles.md) 和 [readme-writing-policy.md](references/readme-writing-policy.md)，选择极简专业、产品展示、技术文档风。`templates/project-readme.md` 是可调整的结构参考，不是强制章节。
5. 由当前代理生成 Markdown；不需要另一个模型服务。将生成内容单独存到临时文件，继续下方安全更新流程。

## README 视觉设计规范加载与执行

在执行 GitHub Profile README 创建、生成、优化或更新任务时，必须优先读取并遵循：

`references/readme-design-guidelines.md`

该文件是 README 视觉设计和排版的统一标准，必须贯穿整个生成过程，不得仅在最终检查阶段参考。

### 执行要求

1. **设计优先**：生成 Markdown 之前，先分析用户资料和现有内容，确定整体视觉风格、配色方案、页面布局、模块顺序及组件组合，不允许直接堆积文字和徽章。
2. **统一风格**：根据用户定位选择合适的设计风格，统一 Banner、标题、技术图标、项目卡片、统计组件和社交链接的视觉表现。
3. **合理排版**：优先突出个人定位、技术方向和代表性项目。控制页面信息密度，避免重复内容、过多 Emoji、无意义分隔线和过度装饰。
4. **组件化设计**：根据实际内容灵活组合 Hero Banner、About Me、Tech Stack、Featured Projects、GitHub Stats、Contribution 和 Connect 等模块，不要求所有模块强制出现。
5. **真实兼容**：只使用 GitHub 支持的 Markdown、HTML 和 SVG 能力。所有图片、图标、徽章和统计卡片必须使用真实有效的资源，不得编造个人信息或统计数据。
6. **视觉验收**：README 生成后，必须依据设计规范检查整体布局、颜色统一性、图片比例、模块间距、技术图标、移动端阅读体验及 GitHub 渲染兼容性。具备浏览器能力时，应优先使用实际 GitHub 页面截图进行视觉检查。
7. **迭代优化**：如果页面存在布局拥挤、视觉不统一、内容层级不清晰或组件堆积等问题，必须先调整设计，再交付结果，不能仅通过 Markdown 语法检查就判定完成。

### 最终交付标准

最终 README 必须达到以下要求：

- 第一屏能够快速识别用户身份和技术定位。
- 页面具有统一、协调的视觉风格。
- 模块布局清晰，信息层级合理。
- 技术栈和项目展示美观、有序。
- 统计卡片和装饰元素适量。
- 图片、链接和 SVG 资源有效。
- GitHub 页面正常渲染。
- 不存在明显的排版问题。

**核心原则：将 README 当作一个开发者个人作品集进行设计，而不是一份普通 Markdown 文档。视觉设计优先于组件堆砌，内容质量优先于装饰数量。**

执行边界：该标准不授权改写只读原版、扩大管理区块范围或自动发布。配色应用于可控图片/SVG/组件，不能靠 CSS 改 GitHub 页面主题；SVG 作为图片资源验证，不假设内联 SVG 可用。截图验收不得通过未经同意的发布来实现；候选稿只能本地/API 预览时，明确标注线上与移动端等未验证项，不将原版截图当候选稿验收结果。

## HTML 优先排版

执行 README 创建、设计、生成或重排前，读取 [github-html-layout.md](references/github-html-layout.md)。优先使用 GitHub 支持的 HTML 标签和已核验的原生排版属性组织页面，再结合 Markdown 正文；不要默认把标题、介绍与项目描述画成 SVG。这里的“样式”是原生标题、表格、折叠、强调、对齐和图片尺寸，不是任意 CSS：不依赖用户 `style`/`class`、外部样式表、Flex/Grid 或 JavaScript。普通段落与代码不必强制改为 HTML。

先核对 API 过滤后标签/属性，再做手机与主题视觉验收。用户只要求重新排版时保留原内容、链接和资源；折叠不是删除，但仍是展示变化，关键内容不能默认隐藏。HTML 优先不授权修改只读原文、新素材上传或 GitHub 发布。

## 个人主页 README

1. 创建、生成、优化或更新时，**优先读取 [readme-design-guidelines.md](references/readme-design-guidelines.md)**，再读 [profile-readme.md](references/profile-readme.md) 的检查与创建流程。通过 `gh api user` 验证账号，再检查 `USERNAME/USERNAME` 仓库元信息和默认分支根目录 README；不能用当前工程 README 或旧候选稿替代。
2. **仓库存在则直接获取原版**，报告仓库、分支、文件路径和 SHA；只是查看/预览时到此进入原版展示，不额外生成文案或采集全年活动。仓库缺失时按参考文档区分“不存在”和“无权限/网络失败”，给出详细创建步骤；经明确确认后才创建公开同名仓库并初始化 README，再重新读取验证。仓库存在但 README 缺失/为空，或仓库私有时分别处理，不重复建仓、不擅自公开。
3. 用户要求生成/优化后，才执行 `python3 scripts/github_snapshot.py --scope account --days 365 --output /tmp/account-evidence.json`。默认只使用公开证据；候选稿与原版分开保存和标注。
4. 只有用户同意统计私有活动时使用 `--include-private`，仍永远匿名，不提供显示私有名称的选项。组织成员关系不等同于雇佣关系。
5. 从真实说明和贡献中选择少量重点项目，fork 有活动时链接 upstream，不作为原创项目。注明时间窗口、来源和统计截断限制，不能把不完整统计当完整总量。
6. **生成/优化前读取 [github-markdown-rules.md](references/github-markdown-rules.md) 与 [github-html-layout.md](references/github-html-layout.md)**，按官方展示条件、GFM 写法和 HTML 优先排版边界编写。使用个人主页风及 `templates/profile-readme.md` 的结构参考；仅省略不适用的模板章节，用户要求保留的原内容不得删除。完成静态检查和 GitHub 渲染验收后进入安全更新流程。不得将本 skill 的设计建议称为官方硬性要求。

## GitHub 渲染版式预览

用户要看 README 版式或接近 GitHub 的显示效果时，读取 [github-preview.md](references/github-preview.md)。个人主页先按上节定位仓库；原版使用根目录 README 的 GitHub HTML 响应，不改写正文；只有生成/优化请求才使用 `scripts/preview_github.py` 将候选 Markdown 发送至 GitHub Markdown API。两者生成带官方 CSS 的本地预览，不以自定义 CSS 设计稿代替。告知内容来源及发送目的地，不发送私有资料。

```bash
python3 scripts/preview_github.py --file /absolute/README.candidate.md --repo OWNER/REPO --output-dir /absolute/new-preview-directory
```

检查输出警告并打开产物。明确称“GitHub API 渲染 + 官方 CSS 的本地预览”，不是 GitHub 在线页面或发布后截图；页面增强、相对资源、容器与主题仍可能不同。无需修改源 README 或执行 commit/push。

## 安全更新和校验

读取 [safety-rules.md](references/safety-rules.md)。统一使用无名称 START/END 标记，不自动迁移其他 skill 的命名标记。重复、反序、残缺或混合标记都停止。

```markdown
<!-- README-AUTO-UPDATE:START -->
由代理生成的内容
<!-- README-AUTO-UPDATE:END -->
```

```bash
# 先预览。区块不存在时，先取得创建区块的用户授权，再加 --allow-create。
python3 scripts/update_readme.py --file /absolute/project/README.md --content-file /tmp/generated.md --mode preview --preview-file /tmp/readme-preview.md
python3 scripts/validate_readme.py --file /tmp/readme-preview.md --base-dir /absolute/project
# 用户确认候选内容后，使用预览输出的原始 hash；创建区块时重复 --allow-create。
python3 scripts/update_readme.py --file /absolute/project/README.md --content-file /tmp/generated.md --mode update --confirm-write --expected-sha256 ORIGINAL_HASH
```

明确展示 Diff、风格、证据限制和链接/图片待核查事项后，才能把人类确认转换为确认参数。参数不是人类授权的替代品。全文重写先用 `--confirm-rewrite --mode rewrite --dry-run` 预览；正式写入去掉 `--dry-run`，也需 `--confirm-write` 和原始 hash。脚本原子写入并备份，区块之外的字节（含 CRLF、尾随空白）保持不变；hash 防止预览后外部修改。

校验器检查常见 Markdown、HTML、锚点、本地资源和敏感信息，但不是完整 CommonMark 解析器或事实验证器。远程链接不自动发网络请求，代理用浏览器验证公开链接；不要对私有地址发请求或绕过访问限制。

## 发布

在授权用户的个人主页仓库或项目的专用本地 checkout 中操作，不把当前无关工程当作目标。发布器不创建仓库，缺失个人仓库先走上面的独立 setup 确认流程；不混入其他代码。先使用 `gh repo view OWNER/REPO --json nameWithOwner,url,defaultBranchRef` 验证目标。

```bash
python3 scripts/publish_readme.py --repo /absolute/checkout
# 展示 Diff、远程目标、hooks 策略，取得 commit 和 push 各自授权后：
python3 scripts/publish_readme.py --repo /absolute/checkout --confirm-commit --confirm-push --expected-sha256 README_HASH --expected-diff-sha256 DIFF_HASH
```

发布器要求 README 已跟踪、索引为空、分支与本地 upstream 对齐。拒绝推送既有未发布提交；推送前验证远程 HEAD 没变化。为防止任意项目 hooks 引入副作用，提交/推送不执行本地 hooks，提前告知用户；如用户要求 hooks，不使用该发布器，另协商流程。失败保留本地提交，停止并报告，不 force push、不自动重试。校验可恢复备份，任何恢复也需确认，不能覆盖用户后续编辑。

最终报告目标、实际写入/发布状态、最终文件路径、备份路径和待验证项。只完成 preview 时不可称“已更新 GitHub”。
