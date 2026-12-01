# GitHub README HTML 优先排版规范

核对日期：2026-12-01。适用对象是 GitHub Flavored Markdown（**GFM**）及 GitHub README 的实际 HTML 渲染，不是 GLM 模型的独立排版语法。

## 1. 来源与证据等级

- **官方明确介绍**：GitHub 写作快速入门介绍 `<picture>` / `<source>` / `<img>`、`<details>` / `<summary>` / `open` 和 HTML 注释；基本语法介绍 `<sub>` / `<sup>`、`<br>` 和命名链接。快速入门不是完整标签或 CSS 白名单。
- **当前 API 实测**：下方常用标签与属性通过 GitHub `POST /markdown`、`mode=gfm` 核对。测试只发送公开的合成示例，没有发布 README。API 保留某属性不保证其在所有 GitHub 页面、设备或未来版本中都有效。
- **实现参考**：`github/markup` 说明 HTML 会经过安全过滤和后续增强。`html-pipeline` 是开源实现参考，不作为 GitHub.com 当前生产环境的完整白名单。

本次输入、API 原始输出、节点属性清单和来源文件 SHA 保存在工程 `outputs/html-compatibility-check/`。这些是该次检查证据，不是运行 skill 必须存在的依赖。

## 2. 本 skill 的实现优先级

**HTML 结构与原生排版属性 → Markdown 语义内容 → 必要的真实图片资源。**

1. 设计、生成或重排时，优先用 GitHub 支持的 HTML 标签和经核验的原生属性组织 Hero、项目、技术栈和联系区域，而不是默认把文字画成 SVG 卡片。
2. 标题、项目名、介绍和技术名称尽量保留为可选择、可复制的文字。普通段落、列表、代码块可以继续用 Markdown；HTML 优先不等于全文机械改写为 HTML。
3. “样式”指 GitHub 原生标题、引用、表格、折叠、强调、对齐、图片尺寸等表现，**不是任意 CSS 样式**。颜色、字体、边框、阴影、圆角主要由 GitHub 主题控制。
4. 原生 HTML 无法实现而且确有视觉价值时，再使用真实产品截图、GIF、PNG 或独立 SVG 图片。新素材、上传或发布需要遵守已有授权边界。
5. 只读预览不改变原文。用户要求“只重新排版、不删内容”时，先列出原模块/链接/资源；不能为了模板精简删除原内容。折叠也是展示变化，不能把身份、主项目或关键说明默认藏起来；必要时使用 `<details open>`。

## 3. 常用标签：可选范围而非完整白名单

除“官方明确介绍”的能力外，以下以本次 API 保留结果为依据。

| 用途 | 标签 | 使用约束 |
| --- | --- | --- |
| 标题层级 | `<h1>`—`<h6>` | 使用连续语义层级；本次直接测试了 `<h2>`，其他层级按需复核 |
| 段落/容器 | `<p>`、`<div>`、`<span>` | `div`/`span` 本身没有自定义卡片样式，也不提供 Flex/Grid |
| 强调 | `<strong>`、`<b>`、`<em>`、`<i>` | 优先语义标签 `strong`/`em`，克制使用 |
| 删除与插入 | `<del>`、`<s>`、`<ins>` | API 保留；不用于伪造装饰线 |
| 上下标与高亮 | `<sub>`、`<sup>`、`<mark>` | `sub`/`sup` 官方介绍；`mark` 本次保留，颜色由平台决定 |
| 引用与换行 | `<blockquote>`、`<br>`、`<hr>` | 不靠大量 `br`/`hr` 堆出留白或重复分隔线 |
| 列表 | `<ul>`、`<ol>`、`<li>`、`<dl>`、`<dt>`、`<dd>` | 可组织技术分类、项目摘要；避免复杂嵌套 |
| 代码/按键 | `<pre>`、`<code>`、`<kbd>`、`<samp>`、`<var>` | 代码高亮优先 Markdown 围栏；不得伪造按钮 |
| 链接与锚点 | `<a>` | `href`/`title`，按需使用官方介绍的 `name`；不依赖自写 `id` 的原值 |
| 表格 | `<table>`、`<thead>`、`<tbody>`、`<tfoot>`、`<tr>`、`<th>`、`<td>` | 最多简单两列视觉布局；窄屏复核，不当复杂网页布局引擎 |
| 图片 | `<img>` | 真实 `src`、有意义的 `alt`，按比例设置尺寸 |
| 响应图片 | `<picture>`、`<source>` + `<img>` | 先放 source，再放必需的 fallback img；官方说明深浅色切换 |
| 折叠 | `<details>`、`<summary>` | 官方支持 `open`；摘要清楚，正文空行正确 |
| 隐藏注释 | `<!-- ... -->` | 仅隐藏显示，源码仍公开，不能保存秘密 |

不要因为某标签在浏览器里存在，就认定 GitHub 支持。`<small>`、`<article>`、`<header>`、`<main>`、`<footer>` 在本次测试没有保留原标签；`<section>` 虽保留，也没有用于 README 排版的必要性，不推荐作为默认组件。

## 4. 原生排版属性：本次 API 保留结果

| 元素 | 可优先考虑的属性 | 注意事项 |
| --- | --- | --- |
| `h2`、`p`、`div` | `align="left/center/right"` | 本次保留 center；其他值及其他标签需要按实际稿复核；不支持布局 CSS |
| `img` | `src`、`alt`、`title`、`width`、`height`、`align` | 本次保留尺寸和 right；优先自然流式，避免浮动干扰后续段落 |
| `source` | `media`、`srcset`、`type` | 深浅色条件官方说明；屏幕宽度条件必须实测，不把它当通用容器媒体查询 |
| `details` | `open` | 无 open 默认折叠；无需脚本 |
| `a` | `href`、`title`、`name` | API 可能为锚点加 `user-content-` 前缀；从真实结果核对 |
| `ol` | `start` | 本次保留 `start="3"` |
| `table` | `width`、`align`、`cellpadding`、`cellspacing` | 本次保留，但 GitHub CSS 可能覆盖表现；尤其不能承诺 `width="100%"` 会铺满 |
| `th` | `align`、`scope` | 本次保留；真实语义表格使用合适的表头 |
| `td` | `width`、`height`、`align`、`valign`、`colspan`、`rowspan` | 本次保留；尺寸是约束/提示，不是响应式 Grid，不滥用跨行跨列 |

`target`/自写 `rel` 在测试链接上未保留；不要依赖自己指定的新窗口行为。图片链接上 GitHub 自动添加的 `target`/`rel` 不代表用户输入的同名属性受支持。

## 5. 不可依赖的样式与能力

- 不写 `<style>`、`<link rel="stylesheet">`、`style="..."`、自定义 `class` 来控制公开 README；本次用户 CSS 被清除或转为文字。
- 不依赖自写 `id` 原值或官方页面内部类名。API 可能重写锚点、添加代码类名、图片样式和 `themed-picture` 等增强包装；**平台生成的样式不是用户可用的接口**。
- 不依赖 `bgcolor`、`border`、`loading`；本次分别从表格/单元格、表格、图片上删除。
- 不使用 JavaScript、事件属性、iframe、表单、按钮、内联 SVG 或 HTML video 创建交互。本次测试相关标签被移除或转义；不能据此推断上传媒体的 GitHub 页面功能也不可用。
- 不把 CSS 的 `color`、`background`、`font-size`、`border-radius`、`box-shadow`、`margin`、`padding`、Flex/Grid、`position` 或 CSS 媒体查询写在 README 中并声称生效。
- 独立 SVG **作为图片文件**有不同的处理边界，不能从其中的绘图/CSS 能力推断 README 文档允许同样的代码。

## 6. HTML 优先组件写法

以下是语法示例，使用 GitHub 的真实公开地址；生成用户稿时替换为已核实资料，不把示例中的 GitHub 标识当用户资产。

### 首屏：原生标题与介绍

```html
<div align="center">
  <h1>开发者姓名</h1>
  <p><strong>真实身份 · 技术定位</strong></p>
  <p>有依据的一句话介绍</p>
</div>
```

### 项目区域：保留真实文字的两列布局

```html
<table>
  <tr>
    <td width="50%" valign="top">
      <h3><a href="https://github.com/github/docs">GitHub Docs</a></h3>
      <p>GitHub 官方文档仓库。</p>
    </td>
    <td width="50%" valign="top">
      <h3><a href="https://github.com/github/markup">GitHub Markup</a></h3>
      <p>标记文件转换工具。</p>
    </td>
  </tr>
</table>
```

两列不承诺窄屏自动变单列。手机上如出现挤压、横向滚动或不可读，改成原生单列 `<h3>` + `<p>`，而不是加无效 `display:flex`。不要为了卡片等高设固定高度、填充空行或大量 `&nbsp;`。

### 技术栈：语义分类优先

```html
<h3>前端</h3>
<p><code>JavaScript</code> <code>TypeScript</code></p>
```

技术必须有真实依据；按需改用已验证的图标 `<img>`，不强制全部图标化。

### 响应图片

```html
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://github.com/github.png">
  <source media="(prefers-color-scheme: light)" srcset="https://github.com/github.png">
  <img src="https://github.com/github.png" alt="GitHub 标识" width="120">
</picture>
```

示例为了使用真实资源，两种主题指向同一图片；实际需要主题切换时，使用真实不同素材。主题行为可能有 GitHub 页面增强，本地 API 预览不能保证完全复现。

### 保留长内容的展开区域

```html
<details open>
<summary>完整项目资料</summary>

这里可继续写 Markdown 正文；正文前后必须保留空行。

</details>
```

`p`/`table`/`div` 内的 Markdown 不保证按预期解析。复杂 HTML 单元格优先直接写 `<a>`/`<p>`/`<strong>`；需要 Markdown 的区域明确划分 HTML 块边界。

## 7. 执行与验收

1. 在设计计划中列出 HTML 标签、原生属性、图片与 fallback，而非只列“蓝色主题”等无法落地的 CSS 目标。
2. 以本规范与设计规范编写独立候选稿，不改变只读原文。
3. 静态检查标签闭合、链接/相对资源、敏感信息和原内容保留清单。校验器不是 GitHub HTML 白名单验证器。
4. 通过 GitHub Markdown API 检查**过滤后的** HTML；对齐、尺寸、主题 source、details/open 和表格属性被删除/改写时，修改方案。
5. 使用官方样式预览，检查真实 GitHub 页面时遵守发布授权；本地自定义 CSS 不能补足 README 中失效的能力。
6. 复核手机文字、表格溢出、图片比例、暗色和展开区。不能把“API 保留属性”当作视觉验收通过，也不擅自发布来取得截图。

## 官方文档与实现参考

- 用户提供的快速入门（移除跟踪参数）：https://docs.github.com/zh/get-started/writing-on-github/getting-started-with-writing-and-formatting-on-github/quickstart-for-writing-on-github
- 基本语法：https://docs.github.com/zh/get-started/writing-on-github/getting-started-with-writing-and-formatting-on-github/basic-writing-and-formatting-syntax
- 折叠区域：https://docs.github.com/zh/get-started/writing-on-github/working-with-advanced-formatting/organizing-information-with-collapsed-sections
- GFM 正式规范：https://github.github.com/gfm/
- Markdown API：https://docs.github.com/en/rest/markdown/markdown
- GitHub 渲染流程：https://github.com/github/markup
- 开源过滤器参考（非生产白名单）：https://github.com/gjtorikian/html-pipeline/blob/main/lib/html_pipeline/sanitization_filter.rb
