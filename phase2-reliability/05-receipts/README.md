# 05-receipts｜幂等与对账：支付型副作用结果未知

> 预计 50 分钟｜真实链路 + 教学扩展｜P0：面试速成

## 事故场景

模拟商城已下单，但本地只看到超时；用户再次说确认。

## 源码走读（10 分钟）

[app/services/commerce/service.py:458–505](https://github.com/Bensonluo/rag_chatbot/blob/be1de72ee7ee0e66bc261d2df7ec9d949194013a/app/services/commerce/service.py#L458-L505)（固定 commit，下面是原码节选，省略前后文）。

```python
elif operation.kind == "order":
    result = await self.port.create_order(owner, args["quote_id"], operation.id)
elif operation.kind == "payment":
    result = await self.port.create_payment(owner, args["order_id"], operation.id)
```

**实际处理：** 业务写和回执同事务提交。调用前持久化 operation.id + request hash；超时进入 unknown，按原 key 查回执。

**为什么这样做：** 同 key 同语义重放、换语义拒绝。超时不换键；缺少可靠查单能力时保留待核实并有人工出口。不能把空读定义成未执行。

## 故障实验（15 分钟）

在学习仓库根目录运行。第一条故意失败（退出 1），先读 observed 与 expected 的差异；第二条修正并记录证据。

```bash
python3 study.py lab 05-receipts --mode broken
python3 study.py lab 05-receipts
```

练习代码：[`kit/scenarios.py`](../../kit/scenarios.py) 的 `receipt()`（从文件末尾 `CASES` 可查）。在 [`kit/runtime.py`](../../kit/runtime.py) 看对应机制；部分反例直接写在场景中。实验只用合成输入，不等价于线上验证。

**原仓测试入口（选做）：** 在 `rag_chatbot` 仓库根目录、该项目自己的测试环境里跑。下列不属于离线门禁。

```bash
python -m pytest --no-cov -q app/tests/unit/services/commerce/test_external_provider_integration.py::test_external_unknown_order_reconciles_from_provider_receipt
```

### 代码示例（本学习仓库）｜[kit/runtime.py:180](../../kit/runtime.py#L180)

```python
def reconcile(ledger: Ledger, provider: Provider, tenant: str, action: str) -> str:
    try:
        receipt = provider.lookup(tenant, action)
    except ReceiptUnavailable:
        receipt = None
    return ledger.settle(tenant, action, receipt)
```

**对照输出：**

- `side_effects`：失败版 `2` → 正确约束 `1`。

## 动手改一处（15 分钟）

让 lookup 抛 ReceiptUnavailable，断言 unknown 且业务笔数不变。

不要改原仓的生产逻辑来让测试变绿；先在学习仓库补失败断言，再改参考实现或在独立分支做。

## 面试追问（10 分钟）

先闭卷回答，再展开对照：

### 1. 幂等键为什么不等于 conversation ID？

<details><summary>对照要点</summary>

同会话存在多笔独立操作；键应标识一笔授权的逻辑操作。

</details>

### 2. 同 key 不同 payload？

<details><summary>对照要点</summary>

核对 canonical fingerprint 并冲突，不能把旧回执冒充新结果。

</details>

### 3. not_found 能立即重试吗？

<details><summary>对照要点</summary>

只有供应商保证原动作已终结且不可能迟到提交才可释放；弱一致空读不行。

</details>

## 自己验收

- [ ] 能指到本课源码，说明实际做法和教学扩展的分界。
- [ ] 能解释故意失败的字段，修正版实验通过。
- [ ] 录一段 60–90 秒回答：故障 → 决策 → 不变量 → 测法 → 剩余风险。用任意本地 Markdown 写这四项：`事故:`、`取舍:`、`证据:`、`边界:`，再运行 `python3 study.py review 05-receipts --notes 你的复盘.md`。
