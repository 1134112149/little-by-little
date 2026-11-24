# Little by Little V1.7 · Evaluation Studio（固定 10 用户演示版）

## 1. 先看结论

这是一份**可独立打开的静态多用户后台交互原型**，模拟工作台已经拥有 V1.5 RAG、V1.6 单 Agent 与 Workflow、V1.7 多 Agent 后的运营与评测视图。

**不是实际生产监控，不包含真实用户数据，也不代表这些版本已完成真实开发或评测。**

- `index.html`：单文件 HTML Demo，CSS / JavaScript / 冻结数据均内嵌。不依赖 CDN，不需要联网，不会写入数据库。
- `fixed_demo_data.json`：与页面内嵌数据完全相同的冻结数据，方便审查、核对指标。
- `01_overview.png`、`02_rag.png`、`03_agents.png`、`04_eval.png`、`05_mobile.png`：实际浏览器渲染截图。
- `validate_fixed_data.py`：仅检查合成数据内部一致性和跨用户引用边界，不做性能或安全认证。
- `build_data.py` 和 `index.template.html`：完整源代码；重新运行会生成同一批确定性数据。正式版应换成服务器授权接口。

## 2. 如何查看

直接双击 `index.html` 使用 Chrome / Edge 打开。或将文件拖入浏览器。

通过左侧菜单切换七个页面：运营总览、用户与工作台、RAG 知识库、Workflow / Agent、评测实验室、运行轨迹、安全与审批。顶部可按虚构用户筛选。点击数据表格行，展开该条记录的详情。右上角可导出数据 JSON。

顶部显著显示「固定合成 Demo · 非真实成绩」。所有筛选仅从同一冻结数组重新计算，不发起新的模型请求，不会随操作产生随机记录或额外测试成绩。

## 3. 固定数据范围（口径已冻结）

| 数据类别 | 规模 / 定义 |
|---|---|
| 用户 | 10 位完全虚构的昵称和身份 |
| 统计区间 | 2026-11-17 至 2026-11-23（UTC+8） |
| 每日业务日志 | 70 条（10×7），任务、习惯、专注、聊天次数和收支记录 |
| 财务摘要 | 70 条固定日账目，金额单位为人民币 |
| 上传文件 | 28 份模拟 DOCX/PDF/MD，其中 23 份 `ready`、2 份 `queued`、1 份 `processing`、2 份 `failed` |
| RAG 评测 | 24 道具有预置答案与布尔评分标签的问题 |
| Agent 对照 | 12 道相同任务 × Workflow / 单 Agent / 多 Agent = 36 次规划运行 |
| Workflow 业务运行 | 22 条固定记录 |
| Trace | 10 条有步骤耗时的静态运行轨迹 |
| 人工审批 | 19 条模拟草稿及其状态 |
| 安全审计 | 3 条模拟阻断事件 |

### 核心指标计算方式

- **活跃用户（7日）**：该用户存在至少一条 `tasks_planned + focus_minutes + chat_turns > 0` 的活动日，按用户去重。示例为 10/10，不是 10 位真实活跃用户。
- **任务完成率**：`Σ tasks_completed / Σ tasks_planned`，193/260 ≈ 74.2%。不能把它解释为独立任务完成准确率。
- **习惯完成率**：`Σ habits_completed / Σ habits_target`，328/396 ≈ 82.8%。
- **专注时长**：`Σ focus_minutes / 60`，约 127.3 小时。
- **索引完成率**：`ready 文档数 / 全部上传文档数` = 23/28 ≈ 82.1%，不是 Chunk 索引完整率。
- **文件命中率**：`file_hit=true / RAG题数` = 21/24=87.5%。
- **正确段落召回**：`chunk_hit=true / RAG题数` = 19/24≈79.2%。严格的真实 Recall@5 需要记录检索 top-5 的全部 Chunk 与 gold set；本 Demo 是标注的正确片段命中率，不能直接当作完整 Recall@5。
- **RAG 答案正确率**：`answer_correct=true / RAG题数` = 17/24≈70.8%。分数是模拟标签，不是模型实测。
- **引用正确率**：`citation_correct=true / has_citation=true 的题数` = 20/22≈90.9%。
- **Agent 同题成功率**：固定 12 个输入快照与评分规则；Workflow 6/12=50.0%，单 Agent 9/12=75.0%，多 Agent 10/12≈83.3%，差距仅 1 道题，不具有统计显著性保证。
- **平均延迟 / Token**：模式下固定样本各运行条目的算术平均。多 Agent 多次调用开销按全部角色合计。
- **未授权写入数=0**：仅表示这份冻结数据中所有记录都如此标注，不能证明真实生产环境没有风险。

### 一个重要限制

10 个虚构用户不足以估计真实人群留存、转化率、泛化性能或商业表现。这份 Demo 只能证明**界面设计、业务数据模型、指标公式和测试流程的一致性**。真实发布时必须先收集用户授权数据、建立独立测试集，并展示样本量、置信区间或适当的不确定性说明。

## 4. 真实后端如何接入

需要由服务端写入、拥有用户归属的最小结构（最终字段应以已有 SQL 核对结果为准）：

- `ai_trace_events(trace_id, user_id, timestamp, module, stage, status, latency_ms, model, prompt_version, error_code, token_input, token_output, metadata)`；只记录脱敏输入摘要，文档正文不可直接进入全局管理列表。
- `eval_datasets(dataset_id, version, owner_id, gold_source, created_at, frozen)`。
- `eval_cases(case_id, dataset_id, scenario_id, user_id, input_snapshot_ref, gold_documents, gold_chunks, reference_answer, expected_tool_calls, constraints)`。
- `eval_runs(run_id, dataset_id, system_version, mode, model_version, started_at, completed_at, status)`。
- `eval_results(run_id, case_id, output_ref, retrieved_chunk_refs, source_mapping, scores, annotations, grader_version)`。
- `agent_runs(run_id, user_id, conversation_id, mode, state, started_at, finished_at, idempotency_key)`。
- `agent_steps(run_id, step_index, tool, status, duration_ms, sanitized_args, result_summary, error_code)`。

多租户的普通用户只能查看自己的记录，管理后台跨用户查看必须进行管理员权限验证、字段脱敏和汇总访问控制；不能把 Demo 的客户端下拉筛选当作安全隔离。模型秘钥、service_role 不得进入前端。

更新方式优先 **Supabase Realtime + 失败时轮询**；输入状态与延迟可近实时更新，回答事实准确率仍需依据 gold 标注（在线后评测或批量离线评测）。

## 5. 截止 2026-11-30 的双项目倒排计划

| 日期 | 开发范围 | 必须验收 |
|---|---|---|
| 11/24 | 本 Demo 评审、方案冻结；核对 V1.5 Worker、RAG 索引真实性 | 数据口径、页面和指标通过审核；定位未完成的真实接口 |
| 11/25 | 真实 V1.5 索引补齐 + 评测表 / Trace 采集 / 实时管理后台首版 | 真实索引、RAG 引用与事件记录都能核验 |
| 11/26 | V1.6 Workflow + 单 Agent，复用读取任务 / 日程 / 专注 / RAG 工具 | 单 Agent 完成一次规划 → 校验 → 草稿 → 审批闭环 |
| 11/27 | V1.7 轻量多 Agent + 单多同题评测 + 统一工作台 Preview | 工作台三模式和后台均可运行，已有业务回归、双用户隔离通过；高风险失败则暂不发布生产 |
| 11/28 | PRD Review Studio：需求、框架、PRD解析与评测集 | 能上传 PRD、结构化解析和回溯章节 |
| 11/29 | PRD 单 / 多 Agent 评审流程 | 四角色结果、主 Agent 去重、原文证据正确 |
| 11/30 | 两项目整体验收，简历证据与演示录屏 | 真实指标、对照评测、失败案例及版本可回退 |

**注意：** 这个排期是高风险的压缩 MVP 计划，不保证每一天所有外部依赖都会顺利。按功能优先级降级，而不是拿虚构 Demo 数字替代真实验收。

## 6. 单 Agent vs 多 Agent 的关键对照原则

多 Agent 完全可能与单 Agent 表现相同或更差。角色分工本身不等于更高准确率。合理比较需要固定：问题、用户数据快照、可用工具、模型版本、评判规则，同时报告 Token、延迟、API 成本。还应设计一次“尽量等 Token 预算”的对照，避免多 Agent 仅靠更多调用预算获得优势。

**本 Demo 的 10/12 和 9/12 只是预先写好的模拟标签**，并不代表项目已经实现的效果；只有真实评测后，才可用于简历或答辩。
