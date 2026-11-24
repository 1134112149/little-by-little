# Little by Little — Personal Growth Workbench

**V1.7 Multi-Agent RC1 · source snapshot (2026-11-24)**

个人成长工作台：任务、习惯、专注、学习计划、财务、多用户账户、私有 RAG、单 Agent 和多 Agent 智能规划。保留原有人类审批机制。

> **状态声明：** 这是用于 GitHub 归档和联测的 RC1 代码，不是经过全部真实账号验收的最终稳定版。V1.7 Edge Function 已部署，但真实四角色 DeepSeek 联测、双账号隔离、Vercel Preview 与真实评测后台仍待完成。Demo 的 10 用户数据全部是**合成样本**，不得作为真实指标。

## 代码目录

| 目录 | 内容 |
| --- | --- |
| `frontend/index.html` | 最新 V1.7 工作台前端候选 |
| `supabase/functions/little-rag-v15` | V1.5 RC5 RAG 后端源码 |
| `supabase/functions/little-agent-v16` | V1.6 单 Agent（只读） |
| `supabase/functions/little-agent-v17` | V1.7 Research / Planning / Reviewer / Supervisor（只读） |
| `worker/` | Docling + SiliconFlow 增强索引 Worker |
| `.github/workflows/` | GitHub Actions 定时处理配置 |
| `demo/evaluation-studio` | 静态 10 用户模拟评测中心 |
| `tests/` | V1.6/V1.7 合约与 Mock 测试 |
| `docs/` | 部署和验收状态说明 |

## 核心技术路线

Vercel（静态 HTML/JS）→ Supabase Auth + PostgreSQL/RLS + Edge Functions → DeepSeek（Function Calling / Multi-Agent）→ V1.5 RAG（BGE-M3 / pgvector / Hybrid + Rerank），Agent 写入必须先通过原有审批机制。

## 本地测试

```bash
node tests/v16/test_contract.cjs
node tests/v16/test_end_to_end_mock.cjs
node tests/v17/test_contract.cjs
node tests/v17/test_mock_run.cjs
```

上述测试是**静态/模拟测试**，不是线上模型和真实用户验收。

## 安全与部署

- 建议仓库初始设为 **Private**，审核前不要公开。
- 不要上传任何 `.env`、JWT、DeepSeek/SiliconFlow API Key、Supabase service-role 密钥、私人文档与真实业务数据。
- 前端使用 Supabase **publishable key**，属于预期公开的客户端配置，但安全仍依赖后端 RLS 与鉴权。
- 生产旧版聊天和审批函数沿用现有 Supabase 部署，**本源码包未包含所有历史版本函数**；不能将此快照当作新 Supabase 项目一键初始化包。
- `supabase/migrations_reference` 中的历史 SQL **仅供参考**，不能直接在现有生产库重复执行。
- `worker` 的 Actions 实际索引效果尚需验收，自动 schedule 已暂时禁用，添加 GitHub Secrets 和验证后再启用。
- V1.6 / V1.7 已以独立函数部署；不要覆写原来的聊天、RAG、审批功能。
- 先用 Vercel Preview 联测，再决定是否发布生产。

参见 `docs/V17_RELEASE_STATUS.md`。
