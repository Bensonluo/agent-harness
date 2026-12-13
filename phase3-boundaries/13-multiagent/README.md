# 13-multiagent｜多 Agent：调度、各自上下文与确定性 Join

> 预计 40 分钟｜架构扩展，不是仓库现有多 Agent 调度｜P1：补齐 / 深挖

## 事故场景

并行研究成本、政策、风险。一个分支超时，一个重复回报，旧一轮结果也晚到。

## 源码走读（10 分钟）

[app/services/commerce/conversation.py:1533–1566](https://github.com/Bensonluo/rag_chatbot/blob/be1de72ee7ee0e66bc261d2df7ec9d949194013a/app/services/commerce/conversation.py#L1533-L1566)（固定 commit，下面是原码节选，省略前后文）。

```python
agent = AgentService(
    planner,
    registry,
    max_steps=settings.COMMERCE_AGENT_MAX_STEPS,
    system_prompt=COMMERCE_PROMPT,
)
```

**实际处理：** 项目相关入口是单个有界 Agent。教学实验演示带 branch ID、epoch 和明确 missing 的编排聚合。

**为什么这样做：** 独立读分支并行，写由协调者裁决；合并按计划顺序，与到达次序无关。定好缺失策略、共享预算、上下文和权限边界。

## 故障实验（15 分钟）

在学习仓库根目录运行。第一条故意失败（退出 1），先读 observed 与 expected 的差异；第二条修正并记录证据。

```bash
python3 study.py lab 13-multiagent --mode broken
python3 study.py lab 13-multiagent
```

练习代码：[`kit/scenarios.py`](../../kit/scenarios.py) 的 `multi()`（从文件末尾 `CASES` 可查）。在 [`kit/runtime.py`](../../kit/runtime.py) 看对应机制；部分反例直接写在场景中。实验只用合成输入，不等价于线上验证。

### 代码示例（本学习仓库）｜[kit/runtime.py:270](../../kit/runtime.py#L270)

```python
def join(plan: list[str], arrivals: list[tuple[str, int, str]], epoch: int) -> dict:
    merged: dict[str, str] = {}
    for branch, attempt_epoch, result in arrivals:
        if branch in plan and attempt_epoch == epoch:
            if branch in merged and merged[branch] != result:
                raise ValueError("conflicting results for the same branch")
            merged[branch] = result
    return {"accepted": [merged[b] for b in plan if b in merged],
            "missing": [b for b in plan if b not in merged]}
```

**对照输出：**

- `accepted`：失败版 `["r", "stale", "r", "e"]` → 正确约束 `["e", "r"]`。
- `missing`：失败版 `[]` → 正确约束 `["cost"]`。

## 动手改一处（5 分钟）

同 branch 注入两个不同有效值，要求明确冲突；从分支汇总扩展一个确定性审批点。

不要改原仓的生产逻辑来让测试变绿；先在学习仓库补失败断言，再改参考实现或在独立分支做。

## 面试追问（10 分钟）

先闭卷回答，再展开对照：

### 1. 什么时候不拆 Agent？

<details><summary>对照要点</summary>

强依赖链、共享写状态、话题简单时单 Agent 或确定性 DAG 更便宜、更好评测。

</details>

### 2. 一个分支失败是否整体失败？

<details><summary>对照要点</summary>

按业务门槛决定；风险结论必需就 fail-closed，备注解释可降级。

</details>

### 3. 怎么做取消和隔离？

<details><summary>对照要点</summary>

传 deadline，取消仅影响尚未执行的工作；结果带 generation，按分支给最小权限。

</details>

## 自己验收

- [ ] 能指到本课源码，说明实际做法和教学扩展的分界。
- [ ] 能解释故意失败的字段，修正版实验通过。
- [ ] 录一段 60–90 秒回答：故障 → 决策 → 不变量 → 测法 → 剩余风险。用任意本地 Markdown 写这四项：`事故:`、`取舍:`、`证据:`、`边界:`，再运行 `python3 study.py review 13-multiagent --notes 你的复盘.md`。
