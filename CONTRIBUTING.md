# 贡献指南

感谢你愿意参与 GitHub README Manager 的改进。

## 项目定位

这是一个面向 OpenClaw / Agent Skills 的 README 专用 skill：当前代理负责分析与写作，Python 3.10+ 标准库脚本负责安全操作。无需模型 API Key、额外 Agent 或 MCP 服务。

## 环境准备

```bash
python3 -m unittest discover -s tests -v
```

所有脚本只使用 Python 标准库，无第三方依赖。运行测试前无需安装任何额外包。

## 工作流程

1. **先讨论再动手**：较大的功能或行为变更，建议先开 Issue 说明动机和方案，避免返工。
2. **保持预览优先**：本 skill 的默认模式是 preview——查看请求直接读取原版；生成/优化请求另存候选稿和 Diff，不改目标。新增功能也应遵守预览优先和安全确认边界。
3. **测试覆盖**：提交前确保新增逻辑有对应测试（`tests/`），并确认全部测试通过：

   ```bash
   python3 -m unittest discover -s tests -v
   ```

4. **Commit 约定**：建议使用语义化提交信息，例如：

   ```text
   feat: 新增 xxx 能力
   fix: 修复 xxx 问题
   docs: 更新 xxx 文档
   test: 增加 xxx 测试
   ```

## 安全约束

本工程处理 GitHub 凭据、私有数据和发布操作，遵守以下边界：

- 不读取、打印或保存 Token 与私有数据；`references/github-access.md` 和 `references/safety-rules.md` 是权威说明。
- 采集器默认排除私有数据；私有统计仅在用户明确同意后匿名使用。
- 发布操作只在管理区块内进行，且 commit / push 需要独立确认。
- 不要在提交中混入敏感信息、个人 Token、真实 .env 或密钥。

## Issue / PR 规范

- **Bug 报告**：说明复现步骤、期望行为、实际行为、Python 版本和运行环境。
- **功能请求**：说明使用场景、目标与最小可用方案。
- **Pull Request**：关联对应 Issue，说明改动范围和测试结果；保持改动聚焦，不夹带无关重构。

## 行为准则

保持友善、尊重和建设性。欢迎不同水平的贡献者，代码评审以帮助改进为目的。
