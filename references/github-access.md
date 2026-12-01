# GitHub 授权与访问

首选 GitHub CLI 已登录状态。`github_auth.py --login` 通过 `gh auth login --hostname github.com --git-protocol https --web` 启动浏览器授权；需要交互终端，用户亲自完成登录和一次性验证码。`gh auth status` 与 `gh api user` 确认授权和账号。缺少 CLI、网络失败、SSO 要求、权限不足均停止，不循环尝试。

采集器兼容 `README_AUTO_UPDATE_GITHUB_TOKEN`、`GH_TOKEN`、已有 `gh auth token`，不使用仓库范围的 Actions `GITHUB_TOKEN` 冒充账号授权。仓库 REST 优先 gh，账号 GraphQL 使用已授权 token。账号采集不公开 Token 或原始错误响应。细粒度 Token 限制为所需仓库的只读 contents/metadata；发布另外需要目标仓库写权限。组织数据依组织策略和 SSO 可用性，不承诺授权后获得所有数据。

公开数据优先。私有活动需明确同意，只保留匿名统计。不能在模型上下文、日志或 README 输出私有仓库名称、描述、语言、URL 或源码；私有仓库详情模式仅返回匿名可用性。不要将私有仓库 README 拉入当前代理。统计缺失不得当 0。

账号 repository/organization/issue connections 分页；按仓库贡献最多 100 个、topics 最多 10 个，命名显示还有 max-repositories 截断。说明覆盖范围及统计口径。restricted 与可见私有贡献不能相加宣称独立活动总数。

官方依据（实现时查验）：
- https://cli.github.com/manual/gh_auth_login
- https://cli.github.com/manual/gh_api
- https://docs.github.com/en/rest/repos/contents#get-a-repository-readme
- https://docs.github.com/en/graphql/reference/objects#contributionscollection
