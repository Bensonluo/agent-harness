# 04-budgets｜预算、限流、并发与超时重试

> 预计 35 分钟｜真实链路 + 教学扩展｜P1：补齐 / 深挖

## 事故场景

一个下游读取连续超时，重试把整个请求拖过截止时间。

## 源码走读（10 分钟）

[app/services/commerce/external_port.py:144–176](https://github.com/Bensonluo/rag_chatbot/blob/be1de72ee7ee0e66bc261d2df7ec9d949194013a/app/services/commerce/external_port.py#L144-L176)（固定 commit，下面是原码节选，省略前后文）。

```python
async def _with_read_retry(self, call: Callable[[], Awaitable[T]]) -> T:
    """Bounded retry for read-only calls; writes never come through here.

    Only ProviderUnknown (timeout, connection failure, 5xx, undecodable
    body) is retried: a read has no side effects, so retrying cannot
```

**实际处理：** ExternalCommercePort 给只读路径预算内重试；写路径不能套同一规则。实验用逻辑时间，无需 sleep。

**为什么这样做：** 端到端 deadline 向下传，下一次请求+退避放不下就停；读重试加抖动，跨租户配额与并发分别控制。写超时先核实原动作。

## 故障实验（15 分钟）

在学习仓库根目录运行。第一条故意失败（退出 1），先读 observed 与 expected 的差异；第二条修正并记录证据。

```bash
python3 study.py lab 04-budgets --mode broken
python3 study.py lab 04-budgets
```

练习代码：[`kit/scenarios.py`](../../kit/scenarios.py) 的 `budgets()`（从文件末尾 `CASES` 可查）。在 [`kit/runtime.py`](../../kit/runtime.py) 看对应机制；部分反例直接写在场景中。实验只用合成输入，不等价于线上验证。

### 代码示例（本学习仓库）｜[kit/runtime.py:76](../../kit/runtime.py#L76)

```python
def retry_read(f: Callable[[], str], *, attempts: int, time_left: int,
               per_attempt: int, backoff: int) -> tuple[str, int]:
    spent = 0
    for count in range(1, attempts + 1):
        if spent + per_attempt > time_left:
            return ("deadline", count - 1)
        spent += per_attempt
        try:
            return (f(), count)
        except TimeoutError:
            if count < attempts:
                spent += backoff * 2 ** (count - 1)
    return ("exhausted", attempts)
```

**对照输出：**

- `status`：失败版 `"exhausted"` → 正确约束 `"deadline"`。
- `attempts`：失败版 `4` → 正确约束 `2`。

## 动手改一处（5 分钟）

加入 429 逻辑分支，按外部语义和剩余预算决定是否等 Retry-After。

不要改原仓的生产逻辑来让测试变绿；先在学习仓库补失败断言，再改参考实现或在独立分支做。

## 面试追问（10 分钟）

先闭卷回答，再展开对照：

### 1. 配额和并发有什么区别？

<details><summary>对照要点</summary>

配额控制窗口总量，并发控制在途数量；排队还需独立上限与等待时间。

</details>

### 2. 为何不用全部自动重试？

<details><summary>对照要点</summary>

重试放大负载与成本，写可能重复执行；应按错误类型和剩余预算决定。

</details>

### 3. 429、5xx、超时如何观测？

<details><summary>对照要点</summary>

看 retry 率、在途、队列等待、deadline 和每成功任务成本；将不确定写单独计数。

</details>

## 自己验收

- [ ] 能指到本课源码，说明实际做法和教学扩展的分界。
- [ ] 能解释故意失败的字段，修正版实验通过。
- [ ] 录一段 60–90 秒回答：故障 → 决策 → 不变量 → 测法 → 剩余风险。用任意本地 Markdown 写这四项：`事故:`、`取舍:`、`证据:`、`边界:`，再运行 `python3 study.py review 04-budgets --notes 你的复盘.md`。
