# 15-trace｜Trace：区分最慢 span 和真正失败阶段

> 预计 40 分钟｜真实链路 + 教学扩展｜P0：面试速成

## 事故场景

模型生成耗时最大，真正失败的是工具回执未知；只看总时长会改错地方。

## 源码走读（10 分钟）

[app/services/agent/service.py:428–466](https://github.com/Bensonluo/rag_chatbot/blob/be1de72ee7ee0e66bc261d2df7ec9d949194013a/app/services/agent/service.py#L428-L466)（固定 commit，下面是原码节选，省略前后文）。

```python
emit(
    TraceEvent(
        stage="cs.tool",
        status="start",
        detail={"tool": tool_name, "step": step},
    )
```

**实际处理：** 项目记录 cs.tool start/end/error 和执行结果；实验分别报告第一个观测到的异常信号和最慢 span。信号需要进一步证据才能确认根因。

**为什么这样做：** 统一 run/attempt/operation 标识，分别观察 route、model、tool、persist、reconcile。对故障和未知写采样保底，业务回执不以 trace 为准。

## 故障实验（15 分钟）

在学习仓库根目录运行。第一条故意失败（退出 1），先读 observed 与 expected 的差异；第二条修正并记录证据。

```bash
python3 study.py lab 15-trace --mode broken
python3 study.py lab 15-trace
```

练习代码：[`kit/scenarios.py`](../../kit/scenarios.py) 的 `trace()`（从文件末尾 `CASES` 可查）。在 [`kit/runtime.py`](../../kit/runtime.py) 看对应机制；部分反例直接写在场景中。实验只用合成输入，不等价于线上验证。

**原仓测试入口（选做）：** 在 `rag_chatbot` 仓库根目录、该项目自己的测试环境里跑。下列不属于离线门禁。

```bash
python -m pytest --no-cov -q app/tests/evaluation/test_guest_commerce_flow.py::test_stream_exposes_router_agent_and_tool_trace_from_entry
```

### 代码示例（本学习仓库）｜[kit/runtime.py:303](../../kit/runtime.py#L303)

```python
def classify(spans: list[dict]) -> str:
    errors = [s for s in spans if s["status"] in {"error", "unknown"}]
    if errors:
        return errors[0]["stage"] + ":" + errors[0]["status"]
    if not spans:
        return "no_trace"
    return max(spans, key=lambda s: s["elapsed_ms"])["stage"] + ":slow"
```

**对照输出：**

- `root_signal`：失败版 `"generation:slow"` → 正确约束 `"tool:unknown"`。

## 动手改一处（5 分钟）

构造无 trace、路由失败和慢工具三组，让分类器输出明确 unknown，不把最大耗时当因果。

不要改原仓的生产逻辑来让测试变绿；先在学习仓库补失败断言，再改参考实现或在独立分支做。

## 面试追问（10 分钟）

先闭卷回答，再展开对照：

### 1. 如何追跨进程或 MCP？

<details><summary>对照要点</summary>

传 trace 上下文，用父子 span 或 links 关联；不要用敏感 payload 当 attribute。

</details>

### 2. 发现 tool timeout 就怪 provider 吗？

<details><summary>对照要点</summary>

看预算消耗、排队、DNS/网络与 provider 查单结论，区分表象和原因。

</details>

### 3. 如何校准归因？

<details><summary>对照要点</summary>

固定输入，一次注入一种故障，人工核对预期阶段和 trace，记录混淆与缺失。

</details>

## 自己验收

- [ ] 能指到本课源码，说明实际做法和教学扩展的分界。
- [ ] 能解释故意失败的字段，修正版实验通过。
- [ ] 录一段 60–90 秒回答：故障 → 决策 → 不变量 → 测法 → 剩余风险。用任意本地 Markdown 写这四项：`事故:`、`取舍:`、`证据:`、`边界:`，再运行 `python3 study.py review 15-trace --notes 你的复盘.md`。

## 延伸资料（官方）

- <https://github.com/open-telemetry/semantic-conventions-genai/blob/main/docs/gen-ai/mcp.md>
