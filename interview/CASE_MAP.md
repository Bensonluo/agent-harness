# 白板快速图：三份状态，四个边界

    入口/身份 -> 路由 -> Loop -> Registry + Hook -> Tool Broker
                           |                           |
                      Graph checkpoint              写前 reservation
                          /                            |
           历史/摘要/长期偏好只供组装                   独立 Provider 收据
                          \                            |
                           Trace / Eval <- 写后对账 <-+

1. Chat/Text 是展示和历史。删除不代表外部状态回滚。
2. Run/checkpoint 是编排状态，不授予权限。
3. 业务事实属于外部权威系统。结果未知优先查原 operation。
4. 请求 ID 区分传输；session ID 标识会话；operation ID 标识逻辑副作用；trace ID 用来关联诊断。不能相互替换。

分题可用：「问题 → 机制 → 约束 → 失败和安全恢复 → 怎么验 → 当前边界」。
