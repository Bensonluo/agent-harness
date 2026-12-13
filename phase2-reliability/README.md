# Phase 2｜可靠执行

| 模块 | 预计 | 内容边界 |
| --- | --- | --- |
| [05-receipts 幂等与对账：支付型副作用结果未知](./05-receipts/README.md) | 50 分钟 | 真实链路 + 教学扩展 |
| [06-restart 断点恢复：真实子进程在提交后退出](./06-restart/README.md) | 55 分钟 | 教学扩展，锚定真实实现 |
| [07-approval HITL：旧审批、改价、角色撤销及重复确认](./07-approval/README.md) | 40 分钟 | 真实链路 + 教学扩展 |
| [08-fencing 并发与任务代次：旧 Worker 不能回写](./08-fencing/README.md) | 40 分钟 | 真实链路 + 教学扩展 |
| [09-stream SSE、断流、取消与 completion](./09-stream/README.md) | 35 分钟 | 真实链路 + 教学扩展 |

阶段验收：每课对应的实验运行通过，并记录口述复盘。

```bash
python3 study.py gate --phase phase2-reliability
```
