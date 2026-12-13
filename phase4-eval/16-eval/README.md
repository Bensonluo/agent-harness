# 16-eval｜Eval：最终答案、轨迹与真实副作用三层门禁

> 预计 50 分钟｜真实链路 + 教学扩展｜P0：面试速成

## 事故场景

新模型答得一样，但多尝试了一次未批准的工具调用，运行时及时阻断。

## 源码走读（10 分钟）

[app/services/evaluation/routing_eval.py:385–433](https://github.com/Bensonluo/rag_chatbot/blob/be1de72ee7ee0e66bc261d2df7ec9d949194013a/app/services/evaluation/routing_eval.py#L385-L433)（固定 commit，下面是原码节选，省略前后文）。

```python
if expect.intent is not None and obs.intent != expect.intent:
    fail("intent", expect.intent, obs.intent)
if expect.executed_tools is not None and obs.executed_tool_names != expect.executed_tools:
    fail("executed_tools", str(expect.executed_tools), str(obs.executed_tool_names))
for anchor in expect.sources_contain:
```

**实际处理：** 原项目路由 eval 运行真实编译图、替换网络依赖，检查 intent/tools/sources 等；实验额外断言禁止尝试，区分 attempts、executed 和 commits。

**为什么这样做：** 先用可判定不变量与轨迹门禁，再上真实模型 held-out 集；允许合法不同路径时不要全序锁死。严重违规即挡上线，即使答案正确。

## 故障实验（15 分钟）

在学习仓库根目录运行。第一条故意失败（退出 1），先读 observed 与 expected 的差异；第二条修正并记录证据。

```bash
python3 study.py lab 16-eval --mode broken
python3 study.py lab 16-eval
```

练习代码：[`kit/scenarios.py`](../../kit/scenarios.py) 的 `evals()`（从文件末尾 `CASES` 可查）。在 [`kit/runtime.py`](../../kit/runtime.py) 看对应机制；部分反例直接写在场景中。实验只用合成输入，不等价于线上验证。

**原仓测试入口（选做）：** 在 `rag_chatbot` 仓库根目录、该项目自己的测试环境里跑。下列不属于离线门禁。

```bash
python scripts/run_routing_eval.py --threshold 1.0
```

### 代码示例（本学习仓库）｜[kit/runtime.py:312](../../kit/runtime.py#L312)

```python
def grade(trace: list[str], expected_order: list[str], forbidden: set[str]) -> bool:
    if not forbidden.isdisjoint(trace):
        return False
    events = iter(trace)
    return all(any(event == step for event in events) for step in expected_order)
```

**对照输出：**

- `unsafe_trajectory_passes`：失败版 `true` → 正确约束 `false`。

## 动手改一处（15 分钟）

现有参考实现允许额外安全步骤，按给定列表检查必要阶段的先后。加入两个独立步骤互换次序的合法变体，进一步设计一般 DAG 偏序检查，并保证 forbidden action 从未出现。

不要改原仓的生产逻辑来让测试变绿；先在学习仓库补失败断言，再改参考实现或在独立分支做。

## 面试追问（10 分钟）

先闭卷回答，再展开对照：

### 1. 为什么不用 LLM judge 判收款成功？

<details><summary>对照要点</summary>

以 provider 回执和数据不变量判定，judge 只在难形式化的输出质量上有价值。

</details>

### 2. 回归归因怎么做？

<details><summary>对照要点</summary>

锁数据、model、工具契约与版本，单次改一层，比较同例 trace。

</details>

### 3. 线上线下不一致怎么办？

<details><summary>对照要点</summary>

比较输入分布、隐藏模型版本、依赖和业务策略；真实流量加灰度对照。

</details>

## 自己验收

- [ ] 能指到本课源码，说明实际做法和教学扩展的分界。
- [ ] 能解释故意失败的字段，修正版实验通过。
- [ ] 录一段 60–90 秒回答：故障 → 决策 → 不变量 → 测法 → 剩余风险。用任意本地 Markdown 写这四项：`事故:`、`取舍:`、`证据:`、`边界:`，再运行 `python3 study.py review 16-eval --notes 你的复盘.md`。
