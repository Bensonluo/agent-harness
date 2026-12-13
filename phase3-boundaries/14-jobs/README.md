# 14-jobs｜长任务：租约、事件驱动与恢复

> 预计 40 分钟｜架构扩展，区别现有会话内事件｜P1：补齐 / 深挖

## 事故场景

一个后台任务抢占成功后卡住，租约过期；第二个 worker 完成，旧 worker 晚到 ACK。

## 源码走读（10 分钟）

[app/services/commerce/notification.py:46–80](https://github.com/Bensonluo/rag_chatbot/blob/be1de72ee7ee0e66bc261d2df7ec9d949194013a/app/services/commerce/notification.py#L46-L80)（固定 commit，下面是原码节选，省略前后文）。

```python
async def claim_next(self, visitor_id: str) -> WatchCard | None:
    """Return the first pending card any source hands over, or None.

    Stops at the first card: one ask per turn. A source that raises
    is skipped — a broken proactive layer must never fail the turn
    it rides on.
```

**实际处理：** 项目通知模块有来源分发；教学 Queue 独立模拟 SQLite 租约、token 和 ack 条件。不声称项目有完整持久调度。

**为什么这样做：** 持久 job ID，带任务代次领取，心跳/lease 续期，ACK 条件写。对外副作用要独立幂等，重试、死信、重对账和 outbox 分开。

## 故障实验（15 分钟）

在学习仓库根目录运行。第一条故意失败（退出 1），先读 observed 与 expected 的差异；第二条修正并记录证据。

```bash
python3 study.py lab 14-jobs --mode broken
python3 study.py lab 14-jobs
```

练习代码：[`kit/scenarios.py`](../../kit/scenarios.py) 的 `queue()`（从文件末尾 `CASES` 可查）。在 [`kit/runtime.py`](../../kit/runtime.py) 看对应机制；部分反例直接写在场景中。实验只用合成输入，不等价于线上验证。

### 代码示例（本学习仓库）｜[kit/runtime.py:297](../../kit/runtime.py#L297)

```python
    def ack(self, token: int, now: int) -> bool:
        with db(self.path) as cx:
            return cx.execute("""UPDATE jobs SET done=1
                WHERE id=1 AND token=? AND until>? AND done=0""", (token, now)).rowcount == 1
```

**对照输出：**

- `stale_ack`：失败版 `true` → 正确约束 `false`。
- `new_ack`：失败版 `false` → 正确约束 `true`。

## 动手改一处（5 分钟）

加租约仅过期未重新领取的 ACK 拒绝；说明副作用为什么仍要外部幂等。

不要改原仓的生产逻辑来让测试变绿；先在学习仓库补失败断言，再改参考实现或在独立分支做。

## 面试追问（10 分钟）

先闭卷回答，再展开对照：

### 1. 为什么消息通常 at least once？

<details><summary>对照要点</summary>

中途宕机时发送/处理/ACK 之间存在不确定窗口，消费者由业务幂等缩小影响。

</details>

### 2. 死信了就算处理了吗？

<details><summary>对照要点</summary>

不算。保存原因与原始操作键，由运营规则核实或人工，避免被错误重放。

</details>

### 3. 持久 job 与 checkpoint 的关系？

<details><summary>对照要点</summary>

job 负责排队和投递，checkpoint 负责恢复工作流；都不能替代业务回执。

</details>

## 自己验收

- [ ] 能指到本课源码，说明实际做法和教学扩展的分界。
- [ ] 能解释故意失败的字段，修正版实验通过。
- [ ] 录一段 60–90 秒回答：故障 → 决策 → 不变量 → 测法 → 剩余风险。用任意本地 Markdown 写这四项：`事故:`、`取舍:`、`证据:`、`边界:`，再运行 `python3 study.py review 14-jobs --notes 你的复盘.md`。
