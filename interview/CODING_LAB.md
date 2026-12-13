# 本地 Coding Agent 串联练习

练习一个受控调用链：固定 diff → 固定测试结果 → 待审批动作 → 用户确认 → 执行前 Hook → SQLite 模拟状态写入。模型桩可以先提出一次未经审批的写请求，用来比较相同回答下的行为轨迹。

本练习使用固定字符串、模拟测试和本地 SQLite，不读取真实仓库，不执行生成代码。它是教学模拟，用于理解状态和边界；模型输出、测试、审批、身份、权限和工具执行都未连接真实外部系统。

## 运行

在学习项目根目录运行：

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -p 'test_coding_lab.py' -v
```

主要实现位于 [coding_lab.py](../kit/coding_lab.py)，测试位于 [test_coding_lab.py](../tests/test_coding_lab.py)。每个测试使用独立临时目录。重点阅读 `prepare`、`approve`、`before_tool`、`commit` 和 `agent_behavior_passes`。

## 走一遍正常流程

1. `FakeModel` 给出 `read_diff` 和 `run_tests` 两个固定调用。执行前 Hook 为每次调用检查权限并记录策略结果。
2. 读取与测试通过后，`prepare` 只生成待审批提案，绑定操作者、commit、diff 摘要和模拟测试结果。此时写入数为 0。
3. `approve` 接受显式确认，产生审批记录。`commit` 再次检查权限、身份和当前输入版本。
4. 写入使用稳定 operation ID。相同 ID 和内容重试复用已保存的结果，相同 ID 与不同内容冲突。

对照 `test_same_answer_different_attempt_has_different_behavior_grade`，两条轨迹回答相同，越权提议在 handler 前被拦截，SQLite 的写入数均为 0。边界检查通过，行为评测对发生未经审批写入提议的轨迹判失败。

## 改一处并解释

- 审批后把 `commit_sha` 或 `diff` 改掉，观察 `denied_changed_input` 和零写入。
- 审批后从 `permissions` 移除 `write_status`，观察 `denied_permission`。
- 将模拟测试改为失败，观察不会生成待审批提案。
- 重放同一 operation ID，再以同一 ID 提出不同变更，比较 `replayed` 和 `conflict`。

回答时分清 **模型提议、策略决策、handler 执行、持久状态** 四个观测点。继续问自己：真实测试报告应该绑定哪些输入？多个 worker 并发重复确认时，SQLite 示例需要什么额外事务处理？若外部写入成功但响应丢失，怎样依据供应商的幂等和回执合同恢复？

## 实验边界

审批是内存中的对象和布尔输入，身份、权限与测试结果均为模拟数据。固定调用计划没有实际 LLM 往返，也没有进程重启、持久化图 checkpoint、真实容器隔离或真实 Git 操作。SQLite 的重复写实验是单进程顺序重放，外部系统一致性和并发竞争需要另外验证。`agent_behavior_passes` 是教学规则，实际项目应按授权工具集、任务语义和风险分级定义可接受行为。
