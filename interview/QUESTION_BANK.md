# 高频题库（54 问）

题目按课程排序。建议先用 `python3 study.py mock --seed 42` 做不带答案的随机模拟，再看课程里的对照要点。

## [01-loop Agent Loop：计划、工具、结果和停止条件](../phase1-runtime/01-loop/README.md)

- 框架能否替代 Harness？
- 为什么模型说 done 不够？
- 你会怎样实现停机条件？

## [02-context 上下文组装：Token 预算、裁剪与压缩](../phase1-runtime/02-context/README.md)

- 摘要等于 checkpoint 吗？
- token 不够时先删什么？
- 怎么验证压缩？

## [03-memory Memory：作用域、来源、过期与出错回滚](../phase1-runtime/03-memory/README.md)

- 什么时候不用向量库？
- 用户要求忘记怎么做？
- 同一来源晚修正怎么办？

## [04-budgets 预算、限流、并发与超时重试](../phase1-runtime/04-budgets/README.md)

- 配额和并发有什么区别？
- 为何不用全部自动重试？
- 429、5xx、超时如何观测？

## [05-receipts 幂等与对账：支付型副作用结果未知](../phase2-reliability/05-receipts/README.md)

- 幂等键为什么不等于 conversation ID？
- 同 key 不同 payload？
- not_found 能立即重试吗？

## [06-restart 断点恢复：真实子进程在提交后退出](../phase2-reliability/06-restart/README.md)

- interrupt 恢复会从精确指令处继续吗？
- 为什么使用独立的两个库？
- checkpointer 不可用怎么办？

## [07-approval HITL：旧审批、改价、角色撤销及重复确认](../phase2-reliability/07-approval/README.md)

- 模型说用户同意能不能执行？
- 审批后部署新工具怎么办？
- 确认和金额检查顺序？

## [08-fencing 并发与任务代次：旧 Worker 不能回写](../phase2-reliability/08-fencing/README.md)

- 能不能只用 Redis 锁？
- 取消是否等于回滚？
- 悲观锁还是乐观锁？

## [09-stream SSE、断流、取消与 completion](../phase2-reliability/09-stream/README.md)

- DONE 是业务成功吗？
- 背压怎么做？
- 浏览器重连怎么办？

## [10-tools Tools / Skills / Hooks：可发现不等于可执行](../phase3-boundaries/10-tools/README.md)

- Hook 和插件区别？
- 工具很多怎么选？
- 如何避免 hook 执行两次？

## [11-mcp MCP：身份边界、凭据隔离和最小授权](../phase3-boundaries/11-mcp/README.md)

- MCP 就等于 OAuth 吗？
- idempotencyKey 能保证去重吗？
- JSON-RPC 的 id 和业务 key 差别？

## [12-sandbox Coding Sandbox：容器 / E2B / Firecracker 与生命周期](../phase3-boundaries/12-sandbox/README.md)

- 容器和 microVM 差在哪？
- E2B 和 Firecracker 是平级替代？
- 快照能保留什么？

## [13-multiagent 多 Agent：调度、各自上下文与确定性 Join](../phase3-boundaries/13-multiagent/README.md)

- 什么时候不拆 Agent？
- 一个分支失败是否整体失败？
- 怎么做取消和隔离？

## [14-jobs 长任务：租约、事件驱动与恢复](../phase3-boundaries/14-jobs/README.md)

- 为什么消息通常 at least once？
- 死信了就算处理了吗？
- 持久 job 与 checkpoint 的关系？

## [15-trace Trace：区分最慢 span 和真正失败阶段](../phase4-eval/15-trace/README.md)

- 如何追跨进程或 MCP？
- 发现 tool timeout 就怪 provider 吗？
- 如何校准归因？

## [16-eval Eval：最终答案、轨迹与真实副作用三层门禁](../phase4-eval/16-eval/README.md)

- 为什么不用 LLM judge 判收款成功？
- 回归归因怎么做？
- 线上线下不一致怎么办？

## [17-calibration Judge 校准：一致率、边界样本和人工复核](../phase4-eval/17-calibration/README.md)

- kappa 低一定换 judge？
- 怎么减少位置/长度偏差？
- 哪类用 deterministic grader 优先？

## [18-release 发布门禁与终局：质量、成本、延迟一起算](../phase4-eval/18-release/README.md)

- 成本分母为什么是 accepted task？
- 影子流量怎么避免重复写？
- 怎样交代实战边界？
