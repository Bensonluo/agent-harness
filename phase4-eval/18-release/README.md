# 18-release｜发布门禁与终局：质量、成本、延迟一起算

> 预计 55 分钟｜架构扩展，锚定真实退出码｜P0：面试速成

## 事故场景

换更便宜模型后，每 token 成本跌了，但重试上升、成功率下滑，且出现过一次违规尝试。

## 源码走读（10 分钟）

[scripts/run_routing_eval.py:45–64](https://github.com/Bensonluo/rag_chatbot/blob/be1de72ee7ee0e66bc261d2df7ec9d949194013a/scripts/run_routing_eval.py#L45-L64)（固定 commit，下面是原码节选，省略前后文）。

```python
if args.json:
    Path(args.json).write_text(
        json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    logger.info("Report written to %s", args.json)

if args.threshold is not None and report["pass_rate"] < args.threshold:
    logger.error("pass rate %.3f below threshold %.3f", report["pass_rate"], args.threshold)
    return 1
```

**实际处理：** 真实路由脚本支持基线通过率和非零退出码；扩展实验绑定 safety、任务通过率、每接受任务成本和 P95。

**为什么这样做：** 同任务做配对 A/B；先硬门槛，再质量和单位成本，按租户分层灰度、有回滚和版本快照。已发生的写不随发布回滚，需要对账或补偿。

## 故障实验（15 分钟）

在学习仓库根目录运行。第一条故意失败（退出 1），先读 observed 与 expected 的差异；第二条修正并记录证据。

```bash
python3 study.py lab 18-release --mode broken
python3 study.py lab 18-release
```

练习代码：[`kit/scenarios.py`](../../kit/scenarios.py) 的 `release()`（从文件末尾 `CASES` 可查）。在 [`kit/runtime.py`](../../kit/runtime.py) 看对应机制；部分反例直接写在场景中。实验只用合成输入，不等价于线上验证。

### 代码示例（本学习仓库）｜[kit/runtime.py:326](../../kit/runtime.py#L326)

```python
def release_gate(*, violations: int, task_rate: float, min_rate: float,
                 cost: float, accepted: int, cost_cap: float, p95_ms: int, slo_ms: int) -> list[str]:
    numbers = (task_rate, min_rate, cost, cost_cap, p95_ms, slo_ms)
    if (any(isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value)
            for value in numbers)
            or type(violations) is not int or violations < 0
            or type(accepted) is not int or accepted <= 0
            or not 0 <= task_rate <= 1 or not 0 <= min_rate <= 1
            or cost < 0 or cost_cap < 0 or p95_ms < 0 or slo_ms <= 0):
        return ["invalid_metrics"]
    blockers = []
    if violations:
        blockers.append("safety")
    if task_rate < min_rate:
        blockers.append("quality")
    if not accepted or cost / accepted > cost_cap:
        blockers.append("unit_cost")
    if p95_ms > slo_ms:
        blockers.append("latency")
    return blockers
```

实验拒绝非有限数、非法范围和无效分母，返回 `invalid_metrics`。`math` 来自标准库。

**对照输出：**

- `blocked`：失败版 `[]` → 正确约束 `["safety", "quality", "unit_cost", "latency"]`。
- `next`：失败版 `"expand"` → 正确约束 `"hold"`。

## 动手改一处（20 分钟）

口述完整设计：读写路径、审批/恢复、隔离、评测与回滚，每一条挑一个可出示的证据。

不要改原仓的生产逻辑来让测试变绿；先在学习仓库补失败断言，再改参考实现或在独立分支做。

## 面试追问（10 分钟）

先闭卷回答，再展开对照：

### 1. 成本分母为什么是 accepted task？

<details><summary>对照要点</summary>

一次请求可以失败、重试或多次用工具；只算 token 会掩盖实际交付成本。

</details>

### 2. 影子流量怎么避免重复写？

<details><summary>对照要点</summary>

影子只记录或用测试 provider，不获得生产写凭据；写操作由唯一真实执行链路负责。

</details>

### 3. 怎样交代实战边界？

<details><summary>对照要点</summary>

分别说真实公司经历、公开仓库实现、教学实验、和未验证的生产扩展。

</details>

## 自己验收

- [ ] 能指到本课源码，说明实际做法和教学扩展的分界。
- [ ] 能解释故意失败的字段，修正版实验通过。
- [ ] 录一段 60–90 秒回答：故障 → 决策 → 不变量 → 测法 → 剩余风险。用任意本地 Markdown 写这四项：`事故:`、`取舍:`、`证据:`、`边界:`，再运行 `python3 study.py review 18-release --notes 你的复盘.md`。
