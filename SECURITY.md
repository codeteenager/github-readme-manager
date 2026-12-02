# 安全说明

## 支持范围

当前最新版本（`main` 分支）接收安全更新。旧版本不再主动维护。

## 报告安全问题

请**不要**在公开 Issue 中提交安全漏洞详情。

发现本项目中的安全问题（如凭据处理、私有数据泄露、发布流程绕过等），请通过以下任一方式私下联系维护者：

- GitHub 私有工单：在 [github.com/codeteenager/github-readme-manager](https://github.com/codeteenager/github-readme-manager) 提 Private vulnerability report（仓库 Settings → Security → Report a vulnerability）
- 或通过仓库主页展示的公开联系方式联系维护者

## 我们如何处理

- 收到报告后尽力在 **72 小时**内确认并回复。
- 修复会通过正常发布流程进入 `main` 分支，并视严重程度决定是否提前发布。
- 敏感细节在确认修复方案前保持私密。

## 已知边界

- `validate_readme.py` 是保守的静态检查，**不是**完整 Markdown/安全解析器；它不能保证内容事实正确，也不保证所有 GitHub 语法兼容。
- 脚本从环境变量或已授权 `gh` 读取凭据，不主动向任何外部地址发送 Token。
- 预览将候选 Markdown 发送至 `github.com` 的 Markdown API 渲染，**不发布**；发送前请勿包含私有资料。
- 发布流程默认不执行 Git hooks，避免仓库内任意 hooks 在文档发布期间产生副作用；如需启用 hooks，请在本工程外自行协商流程。

若你有相关疑问或发现边界场景，欢迎通过上述渠道反馈。
