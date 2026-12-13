# 03-memory｜Memory：作用域、来源、过期与出错回滚

> 预计 35 分钟｜真实链路 + 教学扩展｜P1：补齐 / 深挖

## 事故场景

用户上月的预算偏好已过期，另一个 tenant 里有同名用户；Agent 仍按旧偏好推荐。

## 源码走读（10 分钟）

[app/services/commerce/preferences.py:164–190](https://github.com/Bensonluo/rag_chatbot/blob/be1de72ee7ee0e66bc261d2df7ec9d949194013a/app/services/commerce/preferences.py#L164-L190)（固定 commit，下面是原码节选，省略前后文）。

```python
async def load_active(self, visitor_id: str) -> list[VisitorPreferenceEntry]:
    """Return the visitor's preferences whose TTL (if any) has not passed."""

    now = self._clock()
    async with self._maker() as session:
        rows = (
            (
                await session.execute(
                    select(VisitorPreference)
                    .where(
```

**实际处理：** 真实项目的消费偏好按访客加载 active 条目；实验额外演示 tenant、主体、来源和 as-of 过滤。

**为什么这样做：** 隔离写入、检索、缓存键与删除索引。区分 session、长期偏好、权威业务事实；需要 provenance 和冲突策略，禁止把模型推断当授权。

## 故障实验（15 分钟）

在学习仓库根目录运行。第一条故意失败（退出 1），先读 observed 与 expected 的差异；第二条修正并记录证据。

```bash
python3 study.py lab 03-memory --mode broken
python3 study.py lab 03-memory
```

练习代码：[`kit/scenarios.py`](../../kit/scenarios.py) 的 `memory()`（从文件末尾 `CASES` 可查）。在 [`kit/runtime.py`](../../kit/runtime.py) 看对应机制；部分反例直接写在场景中。实验只用合成输入，不等价于线上验证。

### 代码示例（本学习仓库）｜[kit/runtime.py:68](../../kit/runtime.py#L68)

```python
def read_memory(records: Iterable[Memory], tenant: str, subject: str, as_of: int) -> list[str]:
    return [
        r.text for r in records
        if (r.tenant, r.subject) == (tenant, subject)
        and r.source and r.valid_from <= as_of < r.expires_at
    ]
```

**对照输出：**

- `memory`：失败版 `["valid", "expired", "other-tenant", "no-source", "future"]` → 正确约束 `["valid"]`。

## 动手改一处（5 分钟）

加入两个有效但互相冲突的偏好，按明确优先级选择或要求澄清，并写测试。

不要改原仓的生产逻辑来让测试变绿；先在学习仓库补失败断言，再改参考实现或在独立分支做。

## 面试追问（10 分钟）

先闭卷回答，再展开对照：

### 1. 什么时候不用向量库？

<details><summary>对照要点</summary>

稳定 ID 的权威业务字段先查业务系统；只有模糊检索才考虑 embedding。

</details>

### 2. 用户要求忘记怎么做？

<details><summary>对照要点</summary>

更新主存和索引/缓存与删除可见性，恢复和重放也应遵从当前授权。

</details>

### 3. 同一来源晚修正怎么办？

<details><summary>对照要点</summary>

区分有效时间和记录时间，给可追溯的历史回放单独保留证据版本。

</details>

## 自己验收

- [ ] 能指到本课源码，说明实际做法和教学扩展的分界。
- [ ] 能解释故意失败的字段，修正版实验通过。
- [ ] 录一段 60–90 秒回答：故障 → 决策 → 不变量 → 测法 → 剩余风险。用任意本地 Markdown 写这四项：`事故:`、`取舍:`、`证据:`、`边界:`，再运行 `python3 study.py review 03-memory --notes 你的复盘.md`。
