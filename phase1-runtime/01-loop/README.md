# 01-loop｜Agent Loop：计划、工具、结果和停止条件

> 预计 35 分钟｜真实链路｜P0：面试速成

## 事故场景

模型反复查商品，最后一个可用 step 还要求再调工具。

## 源码走读（10 分钟）

[app/services/agent/service.py:319–427](https://github.com/Bensonluo/rag_chatbot/blob/be1de72ee7ee0e66bc261d2df7ec9d949194013a/app/services/agent/service.py#L319-L427)（固定 commit，下面是原码节选，省略前后文）。

```python
for step in range(self._max_steps):
    model_started = time.perf_counter()
    emit(
        TraceEvent(
            stage="cs.generation",
            status="start",
            detail={"step": step, "tools": len(tools)},
        )
    )
    try:
        response = await self._llm.generate_with_tools(messages, tools)
```

**实际处理：** 每轮输入包含同一个调用 ID 配对的 assistant tool call 与 tool result；运行时决定允许哪些工具和何时退出。

**为什么这样做：** 用 budget/stop reason 终止循环，最后一轮普通工具不再启动，确定性交接可立即结束。不要把截断回报成已完成。

## 故障实验（15 分钟）

在学习仓库根目录运行。第一条故意失败（退出 1），先读 observed 与 expected 的差异；第二条修正并记录证据。

```bash
python3 study.py lab 01-loop --mode broken
python3 study.py lab 01-loop
```

练习代码：[`kit/scenarios.py`](../../kit/scenarios.py) 的 `loop()`（从文件末尾 `CASES` 可查）。在 [`kit/runtime.py`](../../kit/runtime.py) 看对应机制；部分反例直接写在场景中。实验只用合成输入，不等价于线上验证。

**原仓测试入口（选做）：** 在 `rag_chatbot` 仓库根目录、该项目自己的测试环境里跑。下列不属于离线门禁。

```bash
python -m pytest --no-cov -q app/tests/unit/services/agent/test_service.py::TestLoopBound::test_step_budget_exhaustion_stops_cleanly
```

### 代码示例（本学习仓库）｜[kit/runtime.py:25](../../kit/runtime.py#L25)

```python
def run_loop(script: Iterable[str], tools: dict[str, Tool], *,
             max_steps: int, allowed: frozenset[str]) -> tuple[str, list[str]]:
    decisions = iter(script)
    trace: list[str] = []
    for _ in range(max_steps):
        try:
            name = next(decisions)
        except StopIteration:
            return "await_model", trace
        if name == "finish":
            return "completed", trace
        if name not in allowed or name not in tools or tools[name].effect != "read":
            trace += ["denied:" + name]
            continue
        trace += [tools[name].handler()]
    return "steps_exhausted", trace
```

**对照输出：**

- `tool_calls`：失败版 `20` → 正确约束 `3`。

## 动手改一处（5 分钟）

把 max_steps 改成 1，加入一个明确完成的脚本和一个重复读脚本，逐个断言终态。

不要改原仓的生产逻辑来让测试变绿；先在学习仓库补失败断言，再改参考实现或在独立分支做。

## 面试追问（10 分钟）

先闭卷回答，再展开对照：

### 1. 框架能否替代 Harness？

<details><summary>对照要点</summary>

框架供状态机和调度；你仍要定义权限、执行协议、恢复和验收。

</details>

### 2. 为什么模型说 done 不够？

<details><summary>对照要点</summary>

写操作完成必须由领域侧回执确认，模型文本不能盖章。

</details>

### 3. 你会怎样实现停机条件？

<details><summary>对照要点</summary>

分别限制步数、总调用、工具数、时间和成本；暴露终止原因。

</details>

## 自己验收

- [ ] 能指到本课源码，说明实际做法和教学扩展的分界。
- [ ] 能解释故意失败的字段，修正版实验通过。
- [ ] 录一段 60–90 秒回答：故障 → 决策 → 不变量 → 测法 → 剩余风险。用任意本地 Markdown 写这四项：`事故:`、`取舍:`、`证据:`、`边界:`，再运行 `python3 study.py review 01-loop --notes 你的复盘.md`。
