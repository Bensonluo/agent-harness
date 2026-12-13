# 17-calibration｜Judge 校准：一致率、边界样本和人工复核

> 预计 40 分钟｜评测方法扩展｜P1：补齐 / 深挖

## 事故场景

Judge 给了 80% 一致，实际把所有样本判通过，漏掉严重错误。

## 源码走读（10 分钟）

[app/services/evaluation/routing_eval.py:118–150](https://github.com/Bensonluo/rag_chatbot/blob/be1de72ee7ee0e66bc261d2df7ec9d949194013a/app/services/evaluation/routing_eval.py#L118-L150)（固定 commit，下面是原码节选，省略前后文）。

```python
class RoutingExpectation:
    """What one golden turn must produce. Every field is optional; an
    expectation must assert at least one outcome (loader enforces)."""

    intent: str | None = None
    executed_tools: list[str] | None = None
    sources_contain: list[str] = field(default_factory=list)
    content_contain: list[str] = field(default_factory=list)
    content_not_contain: list[str] = field(default_factory=list)
    llm_calls: int | None = None
    prompt_contain: list[str] = field(default_factory=list)
```

**实际处理：** 仓库该处是结构化 expectation（不是 judge 校准实现）；实验用合成标注复现 accuracy 与 kappa 的分歧。

**为什么这样做：** 按高风险切片看 false-accept、false-reject 和一致性，配对盲审、双标、争议仲裁；低基数不下确定结论，重大错误让人复核。

## 故障实验（15 分钟）

在学习仓库根目录运行。第一条故意失败（退出 1），先读 observed 与 expected 的差异；第二条修正并记录证据。

```bash
python3 study.py lab 17-calibration --mode broken
python3 study.py lab 17-calibration
```

练习代码：[`kit/scenarios.py`](../../kit/scenarios.py) 的 `calibration()`（从文件末尾 `CASES` 可查）。在 [`kit/runtime.py`](../../kit/runtime.py) 看对应机制；部分反例直接写在场景中。实验只用合成输入，不等价于线上验证。

### 代码示例（本学习仓库）｜[kit/runtime.py:316](../../kit/runtime.py#L316)

```python
def kappa(pairs: list[tuple[bool, bool]]) -> float | None:
    if not pairs:
        return None
    n = len(pairs)
    observed = sum(a == b for a, b in pairs) / n
    p, q = sum(a for a, _ in pairs) / n, sum(b for _, b in pairs) / n
    chance = p*q + (1-p)*(1-q)
    return None if chance == 1 else (observed - chance) / (1 - chance)
```

**对照输出：**

- `kappa`：失败版 `0.8` → 正确约束 `0.0`。
- `human_review`：失败版 `false` → 正确约束 `true`。

## 动手改一处（5 分钟）

把原始 2 条失败样本换成分层样本，计算每个分层的严重误放行率，保留不能比较的空切片。

不要改原仓的生产逻辑来让测试变绿；先在学习仓库补失败断言，再改参考实现或在独立分支做。

## 面试追问（10 分钟）

先闭卷回答，再展开对照：

### 1. kappa 低一定换 judge？

<details><summary>对照要点</summary>

先看类不平衡、原始混淆矩阵、任务定义和人工一致性。

</details>

### 2. 怎么减少位置/长度偏差？

<details><summary>对照要点</summary>

盲化身份，随机交换 A/B 次序，控制冗长，并对复评稳定性抽样。

</details>

### 3. 哪类用 deterministic grader 优先？

<details><summary>对照要点</summary>

权限、调用轨迹、结构化结果和副作用可验证，优先硬规则。

</details>

## 自己验收

- [ ] 能指到本课源码，说明实际做法和教学扩展的分界。
- [ ] 能解释故意失败的字段，修正版实验通过。
- [ ] 录一段 60–90 秒回答：故障 → 决策 → 不变量 → 测法 → 剩余风险。用任意本地 Markdown 写这四项：`事故:`、`取舍:`、`证据:`、`边界:`，再运行 `python3 study.py review 17-calibration --notes 你的复盘.md`。
