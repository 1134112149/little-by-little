# Little by Little V1.7 Multi-Agent RC1｜部署与测试状态

日期：2026-11-24（实际 Supabase 部署），后端函数 `little-agent-v17`。

## 已完成

- 基于 V1.6 RC1 前端增加可折叠的 V1.7 模式面板，可从同一问题选择「单 Agent 对照」或「多 Agent 协作」。
- 独立 V1.7 Edge Function `little-agent-v17` 已部署到 Supabase 项目 `nekqjecuxzblnqnkxbjw`，状态 **ACTIVE，version 1**。
- 部署后重新读取线上源码并核对内容：**17737 字符，FNV32 = 4143889792**，与部署候选一致。
- 独立四角色 Research / Planning / Reviewer / Supervisor；模型为 `deepseek-flash`，最多 4 次模型调用。
- 身份认证 `getClaims`+`getUser`+AI 白名单；所有数据库读取使用调用者 JWT 与 `user_id` 过滤，遵循原 RLS。
- 只读调用原 `little-rag-v15` 的 `find`；确定性日期、分钟数、重复任务及建议负载验证；无业务写入接口。
- `node tests/test_contract.cjs` 和 `node tests/test_mock_run.cjs` 全部通过：包括 TypeScript 转译、前端 JS 语法、四角色模拟调用、JWT 校验路径与无写入断言。
- `little-agent-v16` 仍为 ACTIVE v1；`little-rag-v15` 仍为 ACTIVE v3。未进行数据库 DDL/DML 迁移。

## 待执行和验收

- 未发布 V1.7 Vercel Preview：尚未核对目前 Vercel 正式前端是否与 V1.6 RC1 版本完全一致，不能直接覆盖。
- 尚未用真实登录会话对 `little-agent-v17` 执行健康检查和正式 DeepSeek 四角色调用。
- 尚未执行真实用户的 RAG+工作台联合规划（旧索引仍为 v14；增强索引需单独检查）。
- 尚未完成第二测试账号 RLS 隔离、完整人工审批回退及 30 题自动评测。
- V1.7 目前只生成建议、引用和临时 Trace 回传，**没有持久化 Trace、没有自动将建议创建为审批草稿、没有真实写入**。

## 端点

`https://nekqjecuxzblnqnkxbjw.supabase.co/functions/v1/little-agent-v17`

只允许已通过 Supabase Auth 验证且在 AI 白名单的用户调用 `health` 或 `run`；调用需按 V1.6 客户端方式发送 Bearer JWT。`verify_jwt=false` 只适配应用层认证模式，并非开放匿名访问。

## Preview 联测与回退

1. 核对生产 `index.html` 当前版本，基于最新真实前端增量合并本包内容。
2. 使用 `vercel deploy` 发布 Preview，不带 `--prod`。
3. 登录 Preview，打开 Little AI → V1.7 协作规划，先选择「多 Agent」，输入带课程、任务和时间约束的具体需求。
4. 浏览器控制台执行 `await window.LLBCloud.agentV17Health()`，预期 `ok=true`，`can_write_business_data=false`。
5. 查看执行轨迹：知识库检索+4角色独立模型执行、Plan 校验、警告、Token 和延迟。
6. 切换单 Agent 对同一问题复测，保存运行结果对照，不能未经测试就宣称多 Agent 优于单 Agent。
7. 如果异常，撤下 Preview / 回退前端；新函数停止被调用即可，不触碰旧函数和数据。
