# 02-context｜上下文组装：Token 预算、裁剪与压缩

> 预计 35 分钟｜真实链路｜P1：补齐 / 深挖

## 事故场景

历史过长，裁剪后系统约束或当前任务被挤掉；压缩摘要丢了报价版本。

## 源码走读（10 分钟）

[app/services/commerce/conversation.py:943–964](https://github.com/Bensonluo/rag_chatbot/blob/be1de72ee7ee0e66bc261d2df7ec9d949194013a/app/services/commerce/conversation.py#L943-L964)（固定 commit，下面是原码节选，省略前后文）。

```python
    Message.role.in_([MessageRole.USER, MessageRole.ASSISTANT]),
)
.order_by(Message.id.desc())
.limit(12)
```

**实际处理：** 项目按最近消息条数取历史；学习实验用词数代替 token。权威字段从业务库重新装配，不从摘要恢复。

**为什么这样做：** 固定政策、当前任务、必要的工具 schema 和输出预留；历史按相关性/近因压缩。把报价 ID/版本作为结构化字段重新读取，失败则澄清。

## 故障实验（15 分钟）

在学习仓库根目录运行。第一条故意失败（退出 1），先读 observed 与 expected 的差异；第二条修正并记录证据。

```bash
python3 study.py lab 02-context --mode broken
python3 study.py lab 02-context
```

练习代码：[`kit/scenarios.py`](../../kit/scenarios.py) 的 `context()`（从文件末尾 `CASES` 可查）。在 [`kit/runtime.py`](../../kit/runtime.py) 看对应机制；部分反例直接写在场景中。实验只用合成输入，不等价于线上验证。

### 代码示例（本学习仓库）｜[kit/runtime.py:43](../../kit/runtime.py#L43)

```python
def assemble(policy: str, task: str, optional: list[str], budget: int) -> list[str]:
    """Toy units are whitespace words. Production must use its provider tokenizer."""
    required = [policy, task]
    remaining = budget - sum(len(s.split()) for s in required)
    if remaining < 0:
        raise ValueError("required context exceeds budget")
    chosen: list[str] = []
    for record in reversed(optional):
        cost = len(record.split())
        if cost <= remaining:
            chosen.append(record)
            remaining -= cost
    return [policy, *reversed(chosen), task]
```

**对照输出：**

- `policy_retained`：失败版 `false` → 正确约束 `true`。
- `words`：失败版 `5` → 正确约束 `8`。

## 动手改一处（5 分钟）

加一个超预算的必需字段，要求清晰失败；加入同一个工具调用和结果成对保留的测试。

不要改原仓的生产逻辑来让测试变绿；先在学习仓库补失败断言，再改参考实现或在独立分支做。

## 面试追问（10 分钟）

先闭卷回答，再展开对照：

### 1. 摘要等于 checkpoint 吗？

<details><summary>对照要点</summary>

摘要是模型上下文投影；checkpoint 是程序可恢复状态；都不替代订单库。

</details>

### 2. token 不够时先删什么？

<details><summary>对照要点</summary>

低相关长历史、过时工具返回；不要删当前权限、任务或未完成事项。

</details>

### 3. 怎么验证压缩？

<details><summary>对照要点</summary>

同一多轮 golden set 对比，检查指代、遗漏、成本与越界，并保留原始证据。

</details>

## 自己验收

- [ ] 能指到本课源码，说明实际做法和教学扩展的分界。
- [ ] 能解释故意失败的字段，修正版实验通过。
- [ ] 录一段 60–90 秒回答：故障 → 决策 → 不变量 → 测法 → 剩余风险。用任意本地 Markdown 写这四项：`事故:`、`取舍:`、`证据:`、`边界:`，再运行 `python3 study.py review 02-context --notes 你的复盘.md`。
