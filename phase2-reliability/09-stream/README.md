# 09-stream｜SSE、断流、取消与 completion

> 预计 35 分钟｜真实链路 + 教学扩展｜P1：补齐 / 深挖

## 事故场景

前端看到文本后断流。订单回执成功，但消息没确认写入；UI 能否显示完成？

## 源码走读（10 分钟）

[app/api/v1/chat.py:635–674](https://github.com/Bensonluo/rag_chatbot/blob/be1de72ee7ee0e66bc261d2df7ec9d949194013a/app/api/v1/chat.py#L635-L674)（固定 commit，下面是原码节选，省略前后文）。

```python
def _sse_trace_frame(event: TraceEvent) -> str:
    """Encode a pipeline trace event as a NAMED SSE event.

    ``event: trace`` frames are invisible to EventSource consumers that
    listen only to ``message`` — the content contract is unchanged —
    while the execution-chain demo panel subscribes to ``trace``.
    """
```

**实际处理：** 真实项目分开 trace、文本和持久 completion；教学实验把业务回执、对话保存和传输关闭三个事件独立记录。

**为什么这样做：** 按 request/session 校验完成帧，区分业务完成、对话写入和连接结束；断流时从权威端点刷新业务，不自动重新发起写。

## 故障实验（15 分钟）

在学习仓库根目录运行。第一条故意失败（退出 1），先读 observed 与 expected 的差异；第二条修正并记录证据。

```bash
python3 study.py lab 09-stream --mode broken
python3 study.py lab 09-stream
```

练习代码：[`kit/scenarios.py`](../../kit/scenarios.py) 的 `stream()`（从文件末尾 `CASES` 可查）。在 [`kit/runtime.py`](../../kit/runtime.py) 看对应机制；部分反例直接写在场景中。实验只用合成输入，不等价于线上验证。

**原仓测试入口（选做）：** 在 `rag_chatbot` 仓库根目录、该项目自己的测试环境里跑。下列不属于离线门禁。

```bash
python -m pytest --no-cov -q app/tests/evaluation/test_guest_commerce_flow.py::test_stream_exposes_router_agent_and_tool_trace_from_entry
```

### 代码示例（本学习仓库）｜[kit/runtime.py:225](../../kit/runtime.py#L225)

```python
def event_view(events: list[dict], request_id: str) -> dict:
    matched = [e for e in events if e["request"] == request_id]
    return {
        "completed_saved": any(e["type"] == "persisted" for e in matched),
        "business": next((e["receipt"] for e in reversed(matched) if e["type"] == "business"), None),
    }
```

**对照输出：**

- `completed_saved`：失败版 `true` → 正确约束 `false`。

## 动手改一处（5 分钟）

加入不同 request 的 persisted 和重复 business frames，断言结果仍按 request 归属。

不要改原仓的生产逻辑来让测试变绿；先在学习仓库补失败断言，再改参考实现或在独立分支做。

## 面试追问（10 分钟）

先闭卷回答，再展开对照：

### 1. DONE 是业务成功吗？

<details><summary>对照要点</summary>

不是；协议流结束、消息持久和业务完成是三回事。

</details>

### 2. 背压怎么做？

<details><summary>对照要点</summary>

有界队列，慢客户端限时和可丢低价值 trace，业务结果由独立状态保存。

</details>

### 3. 浏览器重连怎么办？

<details><summary>对照要点</summary>

恢复可重放事件或查询快照；不要因 UI 重连给同一动作新 key。

</details>

## 自己验收

- [ ] 能指到本课源码，说明实际做法和教学扩展的分界。
- [ ] 能解释故意失败的字段，修正版实验通过。
- [ ] 录一段 60–90 秒回答：故障 → 决策 → 不变量 → 测法 → 剩余风险。用任意本地 Markdown 写这四项：`事故:`、`取舍:`、`证据:`、`边界:`，再运行 `python3 study.py review 09-stream --notes 你的复盘.md`。
