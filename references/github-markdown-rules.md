# 个人主页 README 的 GitHub 编写规范

核对日期：2026-12-01。以下为官方文档的操作性摘要，不是全文转载或完整解析器规范。官方展示条件、Markdown 语法与本 skill 的设计建议分别标注；平台规则变化时重新核对文末来源。HTML 标签、原生排版属性与本次 API 实测结果见 [HTML 优先排版规范](github-html-layout.md)。这里使用的是 GFM，不是 GLM 模型语法。

## 1. 官方主页展示条件

个人主页 README 没有单独的 Markdown 方言，使用 GitHub 的 Markdown 渲染能力。展示前检查：

- 仓库名与个人 GitHub 用户名匹配，仓库为 Public。
- 默认分支根目录包含非空 `README.md`。
- 托管用户账号不支持此功能；不能靠调整 Markdown 绕过账号限制。
- 2020 年 7 月以前创建的同名公开仓库可能需要在仓库页面点击“共享到个人资料”。
- README 删除/变空、仓库转私有或名称不再匹配时，主页 README 会被移除。

符合条件不等于已经观察到显示成功；建仓与检查步骤见 [profile-readme.md](profile-readme.md)。

## 2. GFM 与 GitHub 页面功能的边界

GFM 是基于 CommonMark 的语法规范，包含表格、任务列表、删除线和扩展自动链接等。GitHub 页面还会额外处理渲染结果和进行安全过滤。

- 正式语法可以被解析，不代表原始 HTML 标签/属性最终都会保留。
- GitHub 的提示块、脚注、图表等页面能力不能只凭 GFM 正式规范推断；以对应 GitHub Docs 和实际渲染为准。
- 不将自定义 HTML/CSS 网页当作可发布的 README；本地官方 CSS 预览也不是线上页面验收。

## 3. 常用写法速查

| 用途 | 写法/注意 |
| --- | --- |
| 标题 | `#` 至 `######`，井号后留空格 |
| 强调 | `**粗体**`、`*斜体*`、`~~删除线~~` |
| 上下标 | `<sup>上标</sup>`、`<sub>下标</sub>` |
| 引用 | 行首 `> 引用内容` |
| 行内代码 | 单反引号包围代码 |
| 代码块 | 成对三反引号，可指定语言；代码含三反引号时改用更长外层围栏 |
| 链接 | `[描述性文字](URL)` |
| 图片 | `![有意义的替代文字](图片地址)` |
| 无序/有序列表 | `- 项目` / `1. 项目`，子项按父项内容缩进 |
| 任务列表 | `- [ ] 未完成` / `- [x] 已完成`，在 README 中作为内容显示，不承诺交互编辑 |
| 分隔线 | 空行隔开的 `---` |
| 转义 | 需要按原样显示时用反斜杠转义标点或使用代码跨度 |
| 注释 | `<!-- 注释 -->` 不显示，但源码仍公开，不能藏秘密 |

段落之间留空行。在 `.md` 文件中不能假设源码每次换行都会显示成换行；需要硬换行时使用行尾两个空格、行尾反斜杠或 `<br>`，并检查结果。

### 表格

用于结构化的项目/用途等数据，不当作复杂卡片布局引擎：

```markdown
| 项目 | 用途 |
| :--- | :--- |
| [实际项目名](https://github.com/OWNER/REPO) | 有依据的简短描述 |
```

以上 OWNER/REPO 仅为文档示例；最终候选稿必须替换成已验证地址。表格分隔行至少三个连字符；单元格里的管道使用 `\|`，避免生成依赖多段落或嵌套布局的宽表。

### 链接、章节与图片

- 相对链接相对于当前 Markdown 文件的位置解析，不能把本机绝对路径写进公开 README。
- GitHub 支持标题章节链接；中文、标点、重复标题可能影响自动锚点，应从实际渲染核对，不只依赖本地 slug 算法。
- 仓库内图片优先使用真实相对路径；API 本地预览可能需要独立副本中的绝对公开 URL，不能因此修改原版。
- 自定义定位点可以使用 `<a name="section-name"></a>`；它不自动成为标题大纲的一部分。

### 脚注与提示块

脚注示例：

```markdown
有来源的说明。[^source]

[^source]: 对应来源说明。
```

GitHub 提示块可使用 `NOTE`、`TIP`、`IMPORTANT`、`WARNING`、`CAUTION`：

```markdown
> [!NOTE]
> 需要读者留意的说明。
```

只有内容需要时才用，不当作装饰卡片；最终在目标渲染场景检查。

## 4. 折叠区块

使用 `<details>` 包裹内容，`<summary>` 提供可理解的摘要；Markdown 正文前后保留空行：

````markdown
<details>
<summary>查看更多技术笔记</summary>

### 技术笔记

- 一项有依据的公开资料。

```text
可选代码示例
```

</details>
````

默认折叠；需要默认展开时使用 `<details open>`。主介绍和关键项目不要全部藏起来（本 skill 设计建议，不是 GitHub 硬性要求）。

## 5. HTML 与排版限制

- 视觉结构优先使用 [HTML 优先排版规范](github-html-layout.md) 中 GitHub 支持的标签与已核验原生属性，例如标题、段落、对齐、简单表格、折叠和图片尺寸；普通正文/列表/代码可用 Markdown，不强制全文 HTML 化。
- 不依赖 `<style>`、外部样式表、`style` 属性、CSS 类、自定义字体、Grid/Flex 或 JavaScript 来实现公开 README 布局；GitHub 会对渲染结果做额外处理。
- 不使用脚本、iframe、表单、事件处理器实现交互；不要把 HTML 支持理解为任意网页托管。
- 不维护未经验证的“完整标签/属性白名单”。例如居中或图片尺寸属性，必须以当前 GitHub API 与实际页面验证，而非本地浏览器能显示就认定线上支持。
- 原始 HTML 中的 Markdown 解析受块边界影响；标签闭合、空行和嵌套需检查，避免把后续章节意外包入 HTML 块。

## 6. 本 skill 的写作与验收顺序

这些是流程要求，不冒充官方 Markdown 规则：

1. 先定位并保存原版；仅查看时不修正文案或 HTML。历史错误可报告，不擅改。
2. 生成/优化前读本规范及证据写作要求，选择有依据的章节。推荐一个主标题、连续标题层级、短段落和少量项目；官方并未要求固定模板或单一 H1。
3. 按 GFM 编写 HTML 优先的独立候选稿；链接、图片、技术与贡献主张核实，不生成空占位章节。用户只要求重排时，对照原内容清单保留模块、链接和资源。
4. 静态校验用于发现常见问题，不是完整 GFM 合规认证；不把校验器不支持的合法语法称为 GitHub 禁止。
5. 按 [github-preview.md](github-preview.md) 获取 GitHub 渲染并展示，核查标题、表格、折叠、图片、窄屏与明暗主题；不能实测的项明确列出。
6. 提供原版与候选稿的 Diff，确认后才进入写入/发布流程。保留管理区块之外的内容，不因本规范而自动全文重写。

## 官方来源

- 写作快速入门：https://docs.github.com/zh/get-started/writing-on-github/getting-started-with-writing-and-formatting-on-github/quickstart-for-writing-on-github
- 主页规则与设置：https://docs.github.com/zh/account-and-profile/how-tos/profile-customization/managing-your-profile-readme
- 基本写作与格式：https://docs.github.com/zh/get-started/writing-on-github/getting-started-with-writing-and-formatting-on-github/basic-writing-and-formatting-syntax
- GFM 正式规范：https://github.github.com/gfm/
- 折叠区块：https://docs.github.com/zh/get-started/writing-on-github/working-with-advanced-formatting/organizing-information-with-collapsed-sections
