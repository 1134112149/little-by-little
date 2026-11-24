# Little by Little V1.7 多 Agent 协作规划 RC1

日期：2026-11-24；基础版本：V1.6 单 Agent RC1（独立 Edge 函数），V1.5 RC5 知识库。

## 实施范围

**已编写并部署 RC1 后端**：新增独立 `little-agent-v17` Edge Function，4 个专业角色（Research、Planning、Reviewer、Supervisor），读取 `user_state.document` 和 V1.5 `find`，只读输出规划建议、引用、规则校验、结构化角色轨迹及 Token。独立前端增量添加 V1.7 折叠面板、单/多 Agent 切换、引用/轨迹展开，不删除 V1.6 功能。

**未实现**：持久化 Trace、评测后台自动写入、自动创建审批草稿、审批后计划写入；这些仍由已有工作台模块处理或待后续开发。不得将“规则检测通过”误认为“日程真实有空”或“任务已经执行”。

## 技术路线

| 方面 | V1.6 单 Agent RC1 | V1.7 多 Agent RC1 |
|---|---|---|
| 前端 | HTML/CSS/原生 JS + Vercel | 复用 V1.6，加折叠模式选择 |
| 身份/权限 | Supabase Auth JWT（`getClaims`+`getUser`）、AI 白名单、`user_id` + RLS | 原样采用 JWT 和账号级 RLS，无管理密钥 |
| 后端 | `little-agent-v16` Edge Function | 新增独立 `little-agent-v17` Edge Function |
| 模型 | DeepSeek `deepseek-flash` | 同一 DeepSeek 模型多次独立调用 |
| 编排 | LLM Tool Calling 自主选工具，最多 3 轮和 6 次调用 | Supervisor 固定调度 Research → Planning → Reviewer → Supervisor，最多 4 次模型调用 |
| 工具/数据 | `get_workbench_snapshot`、`search_documents`、`validate_plan` | 复用相同数据路径和规则，含专门的证据、计划、审核角色 |
| RAG | V1.5 `little-rag-v15 find` | 同一接口；检索证据限当前账号 |
| 检索模型 | V1.5 背后可使用 BGE-M3 / BGE-Reranker | 同一 V1.5 技术，不新建索引 |
| 验证 | 单次规则校验 | 规划后的确定性规则校验 + Reviewer 独立审查 |
| 追踪 | 模型、工具、耗时、Tokens 响应回传 | 角色级模型、检索步骤、耗时、Tokens 回传 |
| 审批写入 | 不直接写，继续使用原人工审批 | 不直接写，继续使用原人工审批 |
| 成本 | LLM 通常 1–3 轮 | 常见 4 次 LLM，延迟/Token 可能更高 |

注意：2026-11-24 数据库已有两份 `v14` 文档，但 `kb_chunks_v15` 为 0。**不可宣称 V1.5 增强 Embedding 已真正索引完成**。在升级前需单独做 GitHub Actions Worker 增强索引联测。

## 真实用户操作流程

1. 登录本人 Little by Little 工作台，进入 Little AI。
2. 展开「V1.7 多 Agent · 协作规划」。
3. 选择「多 Agent · 专业协作」或「单 Agent · 对照测试」。
4. 输入：`根据我本周的科研任务、课程进度和已上传资料，规划未来七天，先分析冲突，不要写入任务。`
5. 系统核验 JWT/白名单，按 `user_id` 读取 `user_state`，调用 V1.5 RAG 只读检索。
6. Research 摘要证据；Planning 生成日期级任务；确定性校验；Reviewer 给出独立风险；Supervisor 合并。任一异常会反馈具体阶段，不假装成功。
7. 查看「建议」「工具/角色轨迹」「证据及规则校验」。
8. 若要真实更改任务，请在原「AI 计划草稿 · 人工审批」入口重新生成并批准。RC1 **没有自动将多 Agent 结果写入草稿表**。

## 典型用户画像

- **画像 A — AI 产品学习者**：晚间有学习目标，已上传课程材料。希望 Agent 根据自己的计划完成度和资料找出漏学章节，提出一周学习安排。
- **画像 B — 科研/实习双重角色**：并行处理实验、文章与面试。希望 Agent 先排临近截止的任务，再提课程补齐计划，并警告计划负载与不确定空闲时段。
- **画像 C — 多目标工作台使用者**：有学习、健康和日常习惯，不希望 AI 自主修改。用多 Agent 对照方案，查看风险后选择是否提交原审批入口。

## 部署步骤（增量、禁止直接覆盖生产）

### Step 0 — 版本校验

先备份当前前端，并用 Diff 确认现有部署的 V1.6 `index.html` 与本包基线相匹配。本包是以历史 V1.6 RC1 前端为基础增量制作的，不应直接覆盖未知更新版。

### Step 1 — Supabase 独立函数（已部署 ACTIVE v1，无需重复执行）

打开 Supabase 项目 `nekqjecuxzblnqnkxbjw` → Edge Functions → 创建新函数 `little-agent-v17` → 将 `supabase/functions/little-agent-v17/index.ts` 粘贴至入口并部署。或用已配置好的 Supabase CLI 在仓库根目录执行：

```bash
supabase functions deploy little-agent-v17 --project-ref nekqjecuxzblnqnkxbjw --no-verify-jwt
```

`--no-verify-jwt` 仅匹配 V1.6/V1.5 现有的应用层鉴权方式；代码自身使用 `getClaims` + `getUser` 校验登录。不能删除这两次校验。严禁把 `DEEPSEEK_API_KEY` 等密钥写进前端。本版复用已配置的 Supabase Secrets `DEEPSEEK_API_KEY` 与 `LITTLE_AI_ALLOWED_USERS`。

### Step 2 — 后端真实账号健康检查

登录现有工作台后，浏览器 Console 输入：

```js
await window.LLBCloud.agentV17Health()
```

前提：本包前端 Preview 已部署并登录。预期返回 `ok: true`、`roles` 四项、`can_write_business_data:false`。

### Step 3 — Vercel Preview

在**正确的 Vercel 链接项目**中先备份当前 `index.html`，将本包 `frontend/index.html` 替换，执行：

```bash
vercel deploy
```

不要带 `--prod`。如果线上前端已有更新，必须基于线上文件进行最小合并，不能直接替换。

### Step 4 — 真实联测

在 Preview 中以本人账号输入跨任务、课程资料、未来七天的请求。应看到四角色轨迹、拟议任务、证据及负载检查；审批状态不能自行变化。比较同一问题在单 Agent 与多 Agent 下的成功率、Token、延迟。确保每次都是相同账号、同一数据快照、同一模型版本。

### Step 5 — 第二账号安全性

使用合法测试账号，检查只能读取自身 `user_state` 和知识库；不在 AI 白名单时应得到 `403`。使用无效/过期 Token 得到 `401`。审批 RPC 不应由新函数调用。

## 异常处理

- `401`：确认 Auth session 有效；检查浏览器令牌是否为 Supabase Auth 用户 JWT，而不是 publishable key。
- `403`：检查 `LITTLE_AI_ALLOWED_USERS`，仅放行你授权的测试账号。
- `DEEPSEEK_HTTP_4xx`：核实 DeepSeek API 密钥、余额、模型名及 JSON Output。
- `RAG_HTTP_*`：检查 V1.5 函数授权和 `find`，可在 RAG 不可用时降级为不含知识证据的规划，但不能伪造引用。
- `MODEL_JSON_INVALID`：角色没有产生合法 JSON；保持错误状态，禁止“已完成”误报。
- 日期、重名、负载警告：只读展示；不得绕过原审批 RPC。

## 本地测试

```bash
node tests/test_contract.cjs
node tests/test_mock_run.cjs
```

测试模型与后端均为模拟，不代表云端真实 DeepSeek 调用成功，也不能作为真实准确率或多 Agent 效果指标。

## 回退

1. 前端删除 V1.7 Preview 或还原已备份 `index.html`。
2. 不再调用 `little-agent-v17`；必要时仅删除这一新函数。
3. 保留 `little-agent-v16`、`little-rag-v15`、`little-ai-plan-v131` 及全部用户数据和 RLS。

## 实际发布状态

本轮已直接部署 V1.7 后端 ACTIVE v1，实际在线源代码完整性已核对。Vercel Preview、真实 DeepSeek 调用和跨账号测试仍待执行。见 `RELEASE_STATUS_2026-11-24.md`。
