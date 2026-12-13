# 06-restart｜断点恢复：真实子进程在提交后退出

> 预计 55 分钟｜教学扩展，锚定真实实现｜P1：补齐 / 深挖

## 事故场景

Provider 已提交，Harness 进程退出，连标记 unknown 的机会都没有。

## 源码走读（10 分钟）

[app/services/dialogue/checkpointer.py:51–83](https://github.com/Bensonluo/rag_chatbot/blob/be1de72ee7ee0e66bc261d2df7ec9d949194013a/app/services/dialogue/checkpointer.py#L51-L83)（固定 commit，下面是原码节选，省略前后文）。

```python
cm = AsyncPostgresSaver.from_conn_string(normalize_db_url(self._db_url))
saver = await cm.__aenter__()
await saver.setup()
self._entered_cm = cm
logger.info("Shared Postgres dialogue checkpointer initialized")
```

**实际处理：** 源码有共享图 checkpointer 和业务 Ledger；实验用两个 SQLite 文件，一个子进程提交后 os._exit(73)，父进程重新打开并对账。

**为什么这样做：** 从持久 reserved 识别未结案，而不是重新调用工具；无权威回执继续 unknown。图恢复还要 pin 图/工具 schema 版本或明确迁移。

## 故障实验（15 分钟）

在学习仓库根目录运行。第一条故意失败（退出 1），先读 observed 与 expected 的差异；第二条修正并记录证据。

```bash
python3 study.py lab 06-restart --mode broken
python3 study.py lab 06-restart
```

练习代码：[`kit/scenarios.py`](../../kit/scenarios.py) 的 `restart()`（从文件末尾 `CASES` 可查）。在 [`kit/runtime.py`](../../kit/runtime.py) 看对应机制；部分反例直接写在场景中。实验只用合成输入，不等价于线上验证。

**原仓测试入口（选做）：** 在 `rag_chatbot` 仓库根目录、该项目自己的测试环境里跑。下列不属于离线门禁。

```bash
python -m pytest --no-cov -q app/tests/unit/commerce_provider/test_core.py::test_state_survives_reopen
```

### 代码示例（本学习仓库）｜[kit/crash_worker.py:8](../../kit/crash_worker.py#L8)

```python
    root = Path(sys.argv[1])
    assert Ledger(root).reserve("acme", "A-06", {"units": 1}) == "new"
    Provider(root).execute("acme", "A-06", {"units": 1})
    _exit(73)  # no local settlement, no finally/cleanup
```

**对照输出：**

- `effects`：失败版 `2` → 正确约束 `1`。

## 动手改一处（20 分钟）

在 reserve 后、provider commit 前新增一个退出点，验证恢复只查不补写。

不要改原仓的生产逻辑来让测试变绿；先在学习仓库补失败断言，再改参考实现或在独立分支做。

## 面试追问（10 分钟）

先闭卷回答，再展开对照：

### 1. interrupt 恢复会从精确指令处继续吗？

<details><summary>对照要点</summary>

LangGraph 某些恢复语义会重新进入节点；对副作用需拆节点或幂等。

</details>

### 2. 为什么使用独立的两个库？

<details><summary>对照要点</summary>

能够真实模拟 provider 已提交但本地状态未更新的窗口，而非同库事务。

</details>

### 3. checkpointer 不可用怎么办？

<details><summary>对照要点</summary>

读回合可显式降级；要求持久审批的写路径应拒绝或排队，不能假装已可靠持久化。

</details>

## 自己验收

- [ ] 能指到本课源码，说明实际做法和教学扩展的分界。
- [ ] 能解释故意失败的字段，修正版实验通过。
- [ ] 录一段 60–90 秒回答：故障 → 决策 → 不变量 → 测法 → 剩余风险。用任意本地 Markdown 写这四项：`事故:`、`取舍:`、`证据:`、`边界:`，再运行 `python3 study.py review 06-restart --notes 你的复盘.md`。

## 延伸资料（官方）

- <https://docs.langchain.com/oss/python/langgraph/interrupts>
