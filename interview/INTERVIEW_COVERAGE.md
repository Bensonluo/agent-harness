# 三份面经与学习路线对照

这份索引根据仓库内三份面经梳理，面经来自整理材料，题目可用于识别考查方向。业务实现、规模和面试流程需要面试时确认。优先学共同的生产 Harness，再针对目标岗位补场景。

| 考查主题 | 原题线索 | 阅读和动手入口 | 这次增加的能力 |
| --- | --- | --- | --- |
| Coding Agent 主链路、Loop 和 Hook | 月之暗面基础 2–5，进阶 8、16–17 | [Harness 深挖](HARNESS_DEEP_DIVE.md)，[Loop](../phase1-runtime/01-loop/README.md)，[Hook](../phase3-boundaries/10-tools/README.md)，[Coding 实验](CODING_LAB.md) | 工具请求到审批、隔离执行、恢复及评测的完整合同 |
| Checkpoint、HITL、外部副作用、旧 worker | 月之暗面基础 9–11，进阶 6；高德二面 3、10；KuCoin 二面 3、6–7、三面 7 | [Harness 深挖](HARNESS_DEEP_DIVE.md)，[回执](../phase2-reliability/05-receipts/README.md)，[恢复](../phase2-reliability/06-restart/README.md)，[审批](../phase2-reliability/07-approval/README.md)，[fencing](../phase2-reliability/08-fencing/README.md) | 模型决策、业务账本、provider 回执与恢复点的关系 |
| 上下文、三层 Memory、压缩 | 月之暗面基础 6；KuCoin 一面 9–10 | [Harness 深挖](HARNESS_DEEP_DIVE.md)，[上下文](../phase1-runtime/02-context/README.md)，[Memory](../phase1-runtime/03-memory/README.md) | 带来源的事实保留、工具调用配对与压缩质量诊断 |
| 工具发现、MCP、凭据、沙箱 | 月之暗面基础 4、12、14，进阶 9–10；KuCoin 二面 6–7、三面 8 | [工具](../phase3-boundaries/10-tools/README.md)，[MCP](../phase3-boundaries/11-mcp/README.md)，[沙箱](../phase3-boundaries/12-sandbox/README.md)，[Harness 深挖](HARNESS_DEEP_DIVE.md) | 发现、身份授权、执行隔离与审计分别设边界 |
| 多 Agent、并发预算和共享写 | 月之暗面基础 7–8，进阶 4、7；KuCoin 二面 8–9 | [多 Agent](../phase3-boundaries/13-multiagent/README.md)，[预算](../phase1-runtime/04-budgets/README.md)，[Harness 深挖](HARNESS_DEEP_DIVE.md) | 状态投影、冲突和失败仲裁、预算预留与结算 |
| Trace、Eval、badcase、发布 | 月之暗面基础 15–16，进阶 11–14；高德三面 9–10；KuCoin 三面 3–4、10 | [Trace](../phase4-eval/15-trace/README.md)，[Eval](../phase4-eval/16-eval/README.md)，[校准](../phase4-eval/17-calibration/README.md)，[发布](../phase4-eval/18-release/README.md)，[Coding 实验](CODING_LAB.md) | 检查提议、策略、handler 与业务结果，并用可观测证据归因 |
| 意图识别、混合检索、版本同步、GraphRAG | 高德一面 3、6–8，二面 7–8、11，三面 4、7；KuCoin 一面 4–8、11，二面 10–11、13，三面 5 | [意图与 RAG 深挖](INTENT_RAG_DEEP_DIVE.md)，[出行场景](AMAP_SCENARIOS.md) | 拆解召回、排序、时效、发布版本与实体关系 |
| 出行任务、流式切换、全栈状态、P99 | 高德一面 8、10–12，二面 9–10、12、14，三面 7–10 | [出行场景](AMAP_SCENARIOS.md)，[流式](../phase2-reliability/09-stream/README.md) | 实时路线和 POI、用户改意、旧结果迟到与端到端定位 |
| 手写意图路由、有限 Loop、列表转树 | KuCoin 一面 15、二面 14；月之暗面基础 18 | [手写练习](HANDWRITING.md) | 可运行骨架、边界样例与复杂度 |

## 推荐阅读次序

- **目标是 Harness 岗位**：01 → 05 → 06 → 07 → 10 → 16 → 15 → 11，然后读 Harness 深挖并运行 Coding 实验。现有课程约 5 小时 55 分钟，专题和实验需要额外时间。
- **目标是高德出行方向**：先读出行场景第 1、3、4 节，再回看 06、09、15、16；检索按需读第 2 节。
- **目标是 KuCoin Agent 方向**：先读意图与 RAG 第 1–3 节，再回看 02、03、05、07、16，最后计时完成手写题。

课程实验是确定性教学证据；项目工程经验依照 `rag_chatbot` 源码与测试表述，公司生产经历按本人实际责任和观测讲。不同场景的设计推演应保留明确的假设和验收方式。
