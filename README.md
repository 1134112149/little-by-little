# Little by Little · AI 个人成长工作台

> 把每一天，过成喜欢的样子。让 AI 帮助用户把学习目标变成可执行的任务，并从自己的资料中找到可靠的答案。

**独立产品实践｜2026.09–至今｜个人使用与版本验证**

[产品能力](#产品能力) · [我的职责](#我的职责) · [AI-辅助验证](#ai-辅助验证) · [使用反馈与迭代](#使用反馈与迭代) · [评测中心](#评测中心) · [技术与部署](#技术与部署)

## 产品概述

面向自学者及效率管理人群，整合任务、计划、专注、习惯与复盘等日常管理功能。区别于只记录待办的效率工具，Little AI 能够读取用户已有任务、辅助规划与调整日程，并基于私有学习资料进行带出处的问答。

产品从综合成长工作台逐步将 AI 能力聚焦于学习规划、日程调整和知识管理。个人使用阶段的候选北极星指标为「每周有效计划达成天数」：一周内至少完成一项有效计划任务的自然日数（0–7 天）。

## 产品能力

| 用户遇到的问题 | 产品设计 |
| --- | --- |
| 学习目标很大，不知道今天该做什么 | 结合可用时间与已有任务，辅助拆解阶段、周、日计划 |
| 临时任务打乱安排，手动重排繁琐 | 自然语言调整任务，生成可编辑草稿；用户审批后才允许写入 |
| 资料分散，AI 容易脱离个人文档回答 | 私有 RAG，结合混合检索、重排序、多文档问答与原文引用 |
| 复杂任务需要多步推理，但成本和等待时间也会上升 | 探索单 Agent 和多 Agent 协作，设计按任务复杂度选择架构的策略 |

<!-- PRODUCT_SCREENSHOTS -->

## 我的职责

作为独立产品负责人，我负责需求定义、功能优先级、交互设计、技术选型、AI 辅助开发、部署、验收及迭代。使用 ChatGPT 拆解需求与验收标准，借助 Codex 在已有代码基础上增量开发、排查问题、补充回归测试；关键产品决策及实际体验验收由我负责。

## AI 辅助验证

先明确产品假设与验收条件，再用 AI 辅助生成边界用例、编写测试脚本和分析错误案例。时间冲突、文件 ID、权限、Token 等客观指标由程序检查；计划合理性、答案完整性与证据一致性由人工复核。

| 验证场景 | 指标口径 | 改进方法 |
| --- | --- | --- |
| 学习规划 | 合格计划数 / 测试计划数；检查目标、时间预算、任务完整性 | 工具读取真实进度，分层拆解计划，结构化输出 |
| 日程调整 | 需实质性人工修改的草稿数 / 重排用例数；确认审批不计入修正 | 任务读取、时间约束、草稿校验、审批与写入核验 |
| RAG 问答 | 正确文件命中率、答案准确率、回答级幻觉率；知识库外问题单独检查拒答 | BGE-M3 语义检索、BM25 关键词检索、Rerank 重排序及证据约束 |
| Agent 选型 | 相同任务的成功率、完整链路 Token 消耗、响应延迟 | 固定工作流、单 Agent、多 Agent 对照；复杂任务按需升级 |

上述为产品验收与评测设计口径。真实对照结果需要固定测试集、版本、模型配置和原始运行记录支持。

## 使用反馈与迭代

以下案例来自个人使用与开发验证，不等同于规模化外部用户调研。

**01 · 让 AI 建议真正可执行。** 初期聊天只能给出文字建议，用户仍需手动调整任务。逐步增加真实任务读取、结构化变更草稿及 HITL 人工审批。将建议与写入权限分开，拒绝草稿时不修改工作台。

**02 · 让知识问答有依据。** 实际使用 Dify 集成时发现，文档中有答案却未被召回，部分回答也会偏离问题。随后探索自建混合检索与重排序，优化跨文档问答，将输出调整为「核心结论、文档依据、引用」。后续使用两份学习资料验证了联合问答及来源展示。

**03 · 不为所有任务使用复杂架构。** 在 V1.6 / V1.7 探索单 Agent 与四角色多 Agent 对照，将成功率、Token 和延迟纳入统一评测设计。以单 Agent 为主、复杂任务按需升级是后续调度策略，尚未作为生产收益验收。

## 评测中心

[查看 Evaluation Studio 原始 HTML](demo/evaluation-studio/index.html) · [版本验收记录](docs/V17_RELEASE_STATUS.md)

![评测指标示意图（固定合成 Demo 数据）](docs/portfolio/evaluation-demo.svg)

**数据说明：** 图表根据仓库中 Evaluation Studio 的固定 JSON 样本重新汇总，仅展示指标设计与可视化。Demo 包含 10 个虚构账号、24 条 RAG 用例、12 个规划场景和 36 条架构对照记录。所有结果均为合成样本，并非真实模型运行或真实用户行为数据，不用于证明简历中的实测提升。

<!-- EVALUATION_SCREENSHOTS -->

## 版本演进

| 版本 | 关键变化 |
| --- | --- |
| V1.3.1 | AI 聊天、真实任务读取、结构化草稿与人工审批 |
| V1.4 / V1.4.1 | 私有 RAG、Dify 集成探索 |
| V1.5 | 自建混合检索、重排序、跨文档问答与引用 |
| V1.6 | 单 Agent 对照及评测设计 |
| V1.7 RC1 | Research / Planning / Reviewer / Supervisor 四角色只读协作 |

截至仓库记录 2026-11-24，V1.7 独立 Edge Function 已部署，静态与 Mock 测试通过；真实账号四角色联测、双账号隔离、Preview 和真实评测后台仍待验收。V1.7 只生成建议和临时执行轨迹，不直接写入业务数据。

## 技术与部署

**技术栈：** HTML / CSS / JavaScript · DeepSeek API · Supabase Auth / PostgreSQL / RLS / Edge Functions · BGE-M3 / pgvector / Hybrid RAG / Rerank · Vercel · Docling / SiliconFlow

架构原则：模型负责理解与生成，确定性规则负责约束与校验，用户负责最终授权。多 Agent 候选方案保持只读，业务写入沿用原审批机制。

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

Vercel 静态前端连接 Supabase Auth、PostgreSQL/RLS 与 Edge Functions；后端接入 DeepSeek 的工具调用及多 Agent 能力，并调用 V1.5 RAG 检索服务。业务写入必须先通过原有审批机制。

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

