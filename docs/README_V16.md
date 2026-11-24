# Little by Little V1.6｜单 Agent 最小实现 RC1

**开发日期**：2026-11-24  
**类型**：增量候选实现。**已独立部署 Supabase Edge Function `little-agent-v16`（ACTIVE v1）；前端仍是本地 Preview 候选，未进行真实账户云端联测。**

## 先核对历史：此前有没有 V1.6？

此前已经交付 V1.6 Workflow / 单 Agent / 多 Agent 的**设计方案**，但是截至 2026-11-24 Supabase 函数列表并没有独立的 V1.6 Agent。已有的 `little-ai-context-v131`（预定义范围读取）与 `little-ai-plan-v131`（生成可审批草稿）并不是模型动态调用工具的完整 V1.6 Agent。

## 本 RC1 实现什么

- 独立 Edge Function：`little-agent-v16`。原有 `little-rag-v15`、`little-ai-context-v131`、`little-ai-plan-v131` 不动。
- 使用 DeepSeek `deepseek-flash` 的 Chat Completions Function Calling，最多 3 轮模型往返、6 次工具调用。
- 工具 `get_workbench_snapshot`：按登录用户 RLS 读取 `user_state.document` 中真实任务、日程、专注、学习进度与目标。
- 工具 `search_documents`：以登录用户的 JWT 调用现有 V1.5 `find`，返回真实文件与证据。
- 工具 `validate_plan`：检查候选任务日期、时长、重复任务和日负载，明确无法保证实际日程空闲。
- 接口返回 `trace`、`usage`、引用文件和 `write_performed:false`，为下一版本自动评测做准备。
- 前端 `frontend/index.html` 以 2026-11-17 V1.5 RC5 页面为基线，新增默认折叠的 Agent 输入与运行轨迹面板。

**不包含**：Agent 自动保存计划草稿、真实业务写入、持久 Trace 表、30 条评测集、Multi-Agent；后续版本实施。候选方案如需真实写入，用户继续通过现有 AI 计划草稿 / 人工审批入口操作。

## 安全边界

- `getClaims()` 验证 JWT 后，还通过 `getUser()` 复核真实会话；白名单使用已验证账号邮箱，不使用 `user_metadata` 授权。
- Supabase 浏览器用户密钥 + JWT 形成 RLS 上下文，无服务端管理密钥读取用户数据。
- 禁止动态 SQL、文件操作与任意 HTTP 请求；仅允许 3 个白名单工具。
- 不调用 `.insert()/.update()/.delete()/.upsert()`，不提供直接写入或批准工具。
- RAG 返回的原始片段在模型指令中标记为“不可信资料”；前端仅通过 `textContent` 展示回答。
- 无账号令牌、私有文档、API Key 写入日志。

## 文件

```
frontend/index.html                        # 增量改造的完整工作台前端（Vercel Preview 用）
supabase/functions/little-agent-v16/index.ts # 独立 Supabase Edge Function
build_frontend.py                         # 可审查的前端增量合并脚本
tests/test_contract.cjs                   # 类型语法、函数与写入边界检查
tests/test_end_to_end_mock.cjs            # 模拟 JWT、DeepSeek 工具循环、RAG 的联调测试
```

## 推荐部署顺序（先测试环境，勿覆盖现网）

1. 备份当前正式 `index.html`，确认当前 Vercel 项目使用的页面是否与本包 RC5 基线一致；如基线不同，必须从最新源代码重新合并，不要直接覆盖。
2. **本步骤已完成**：已将新的 `little-agent-v16` 部署至现有 Supabase，状态 ACTIVE v1，无需重复手动部署。若需重新部署时，使用 `supabase/functions/little-agent-v16/index.ts`，保持平台 `verify_jwt=false`（函数内部验证 JWT），其他函数不改。
3. 配置/确认已有 Secrets：`DEEPSEEK_API_KEY`、`LITTLE_AI_ALLOWED_USERS`、Supabase 自动提供的 `SUPABASE_URL`、`SUPABASE_ANON_KEY`（或 `SUPABASE_PUBLISHABLE_KEY`）。仅在 Supabase 控制台编辑密钥，不要发布到前端。
4. 在旧版已登录工作台页面通过现有会话验证函数健康接口（需要有效 JWT，不可用管理员密钥充当用户）：

```javascript
// 当且仅当当前前端已接入本包的 LLBCloud 方法时可运行
await window.LLBCloud.agentV16Health()
```

预期：`ok:true`、`user_verified:true`、`can_write_business_data:false`。

5. 在本机 Vercel 项目目录使用 `frontend/index.html` 替换**经核对的 RC5 基线**，执行 `vercel deploy`，**不要使用 `vercel --prod`**。
6. 打开 Preview，以真实登录账号进入 Little AI → 展开“V1.6 单 Agent”，输入：

   > 结合我本周真实科研任务和已上传的学习资料，帮我拟定未来七天的课程复习计划。请先核查任务负载和时间冲突，只给建议，不写入。

7. 展开工具轨迹，确认至少一次 `get_workbench_snapshot`、文档问题至少一次 `search_documents`，必要时 `validate_plan`；只读，无任务写入。
8. 再用第二个授权测试账号验证不会看到其他用户数据；不需要向正式数据库写入十个模拟用户。

## 失败与回退

| 现象 | 排查 |
|---|---|
| 401 | 检查登录会话有效、HTTP Authorization Bearer 用户 JWT、发布密钥，不要传 Secret Key 作为用户 JWT |
| 403 | 检查 `LITTLE_AI_ALLOWED_USERS` 中是否包含账号邮箱 |
| RAG 4xx/5xx | 先在现有 V1.5 的 `find` 单独测试；V1.6 不修改其接口 |
| DeepSeek HTTP 4xx/5xx | 检查余额、API Key、Chat Completions 的 Function Calling 支持与模型名称 |
| 工具没有执行 | 检查模型 API 的 `tool_calls` 和本次 trace；计划问题未使用工具会被拒绝无依据回答 |
| 计划还未写入 | 这是设计预期：必须沿用原人工审批，V1.6 RC1 不写任务 |
| 页面格式异常 | 恢复原版 index.html；新 Edge Function 不影响现有函数 |

**回退方案**：Vercel Preview 不升级生产；删除 V1.6 测试函数或保持未调用状态。原来的 V1.5 RAG 和 `llb_apply_ai_plan_v131` 均未被修改。

## 当前测试记录

- TypeScript ES2022 语法转译通过。
- 静态检查：没有业务写入 API，JWT 校验、工具上限与前端入口均存在。
- 模拟请求测试：健康接口、两次真实风格模型工具调用、工作台读取、RAG 调用、Trace、Token 统计、缺失 JWT 401 均通过。
- **待验证**：部署函数在真实用户调用下能否成功启动、真实 DeepSeek Function Calling、用户 JWT、现有 RAG 服务在边缘网络中的连通性、Vercel Preview 的实际交互。不能把模拟测试当成真实通过。
