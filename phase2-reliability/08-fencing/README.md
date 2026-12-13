# 08-fencing｜并发与任务代次：旧 Worker 不能回写

> 预计 40 分钟｜真实链路 + 教学扩展｜P1：补齐 / 深挖

## 事故场景

先发起退款，再切换到购物。旧执行器慢半拍返回，想写回旧状态。

## 源码走读（10 分钟）

[app/services/commerce/conversation.py:1287–1314](https://github.com/Bensonluo/rag_chatbot/blob/be1de72ee7ee0e66bc261d2df7ec9d949194013a/app/services/commerce/conversation.py#L1287-L1314)（固定 commit，下面是原码节选，省略前后文）。

```python
    .values(
        session_metadata=metadata, automation_epoch=ChatSession.automation_epoch + 1
    )
)
await db.commit()
```

**实际处理：** 项目在执行新购物前持久提升 automation_epoch；独立实验用两线程争用 reservation、SQL 条件更新拒绝旧代次。

**为什么这样做：** 版本 CAS、unique reservation、fencing token 各管一个窗口；把当前 token 带到可验证副作用的边界。仅靠进程锁跨副本无效。

## 故障实验（15 分钟）

在学习仓库根目录运行。第一条故意失败（退出 1），先读 observed 与 expected 的差异；第二条修正并记录证据。

```bash
python3 study.py lab 08-fencing --mode broken
python3 study.py lab 08-fencing
```

练习代码：[`kit/scenarios.py`](../../kit/scenarios.py) 的 `fence()`（从文件末尾 `CASES` 可查）。在 [`kit/runtime.py`](../../kit/runtime.py) 看对应机制；部分反例直接写在场景中。实验只用合成输入，不等价于线上验证。

**原仓测试入口（选做）：** 在 `rag_chatbot` 仓库根目录、该项目自己的测试环境里跑。下列不属于离线门禁。

```bash
python -m pytest --no-cov -q app/tests/evaluation/test_commerce_task_fencing.py::test_message_insert_failure_keeps_fence_and_recoverable_cart
```

### 代码示例（本学习仓库）｜[kit/runtime.py:220](../../kit/runtime.py#L220)

```python
    def publish(self, epoch: int, value: str) -> bool:
        with db(self.path) as cx:
            return cx.execute("UPDATE task SET value=? WHERE id=1 AND epoch=?", (value, epoch)).rowcount == 1
```

**对照输出：**

- `stale_accepted`：失败版 `true` → 正确约束 `false`。

## 动手改一处（5 分钟）

让三个 worker 同时竞争，增加一个晚到的旧 epoch 结果并验证不会覆盖。

不要改原仓的生产逻辑来让测试变绿；先在学习仓库补失败断言，再改参考实现或在独立分支做。

## 面试追问（10 分钟）

先闭卷回答，再展开对照：

### 1. 能不能只用 Redis 锁？

<details><summary>对照要点</summary>

租约过期后旧进程仍可运行，最终写入侧也必须核对 fencing token。

</details>

### 2. 取消是否等于回滚？

<details><summary>对照要点</summary>

否。取消是控制信号，已交付副作用要核实、补偿或保留，不假定消失。

</details>

### 3. 悲观锁还是乐观锁？

<details><summary>对照要点</summary>

短本地事务根据冲突率选；不要跨网络请求持锁。

</details>

## 自己验收

- [ ] 能指到本课源码，说明实际做法和教学扩展的分界。
- [ ] 能解释故意失败的字段，修正版实验通过。
- [ ] 录一段 60–90 秒回答：故障 → 决策 → 不变量 → 测法 → 剩余风险。用任意本地 Markdown 写这四项：`事故:`、`取舍:`、`证据:`、`边界:`，再运行 `python3 study.py review 08-fencing --notes 你的复盘.md`。
