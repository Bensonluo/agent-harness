# 10-tools｜Tools / Skills / Hooks：可发现不等于可执行

> 预计 40 分钟｜真实链路 + 教学扩展｜P1：补齐 / 深挖

## 事故场景

工具中心召回了一个写工具，模型提供 actor 和内部键，希望跳过确认。

## 源码走读（10 分钟）

[app/services/commerce/tools.py:238–274](https://github.com/Bensonluo/rag_chatbot/blob/be1de72ee7ee0e66bc261d2df7ec9d949194013a/app/services/commerce/tools.py#L238-L274)（固定 commit，下面是原码节选，省略前后文）。

```python
if user_message is None:
    return
# Imported here: conversation imports this module.
from app.services.commerce.conversation import staged_transaction_step

stated = staged_transaction_step(user_message, stage) if stage else None
if stated != step:
    raise ValidationError(
```

**实际处理：** 项目按请求注册工具并在 handler 校验当前任务是否明确要求写；Skills 是说明/工作流，不能授予权限。实验模拟 hook 投影和拒绝。

**为什么这样做：** pre-tool 做 schema/权限/审批；post-tool 验回执并脱敏；低风险 tracing 可 fail-open，授权 hook fail-closed；工具选择不应是唯一防线。

## 故障实验（15 分钟）

在学习仓库根目录运行。第一条故意失败（退出 1），先读 observed 与 expected 的差异；第二条修正并记录证据。

```bash
python3 study.py lab 10-tools --mode broken
python3 study.py lab 10-tools
```

练习代码：[`kit/scenarios.py`](../../kit/scenarios.py) 的 `tools()`（从文件末尾 `CASES` 可查）。在 [`kit/runtime.py`](../../kit/runtime.py) 看对应机制；部分反例直接写在场景中。实验只用合成输入，不等价于线上验证。

**原仓测试入口（选做）：** 在 `rag_chatbot` 仓库根目录、该项目自己的测试环境里跑。下列不属于离线门禁。

```bash
python -m pytest --no-cov -q app/tests/evaluation/test_guest_commerce_flow.py::test_model_cannot_order_before_a_quote
```

### 代码示例（本学习仓库）｜[kit/runtime.py:233](../../kit/runtime.py#L233)

```python
def authorize_call(name: str, fields: dict, allowed: set[str], *,
                   write_tools: set[str], approved: bool) -> dict | None:
    if name not in allowed or (name in write_tools and not approved):
        return None
    return {key: value for key, value in fields.items() if key in {"query", "resource"}}
```

**对照输出：**

- `read_keys`：失败版 `["actor", "internal_key", "query"]` → 正确约束 `["query"]`。

## 动手改一处（5 分钟）

给 allowlist 加一个只读工具，再验证出现在 schema 里不等于拥有写权限。

不要改原仓的生产逻辑来让测试变绿；先在学习仓库补失败断言，再改参考实现或在独立分支做。

## 面试追问（10 分钟）

先闭卷回答，再展开对照：

### 1. Hook 和插件区别？

<details><summary>对照要点</summary>

Hook 是稳定生命周期拦截位；工具/插件是能力实现。授权判定必须脱离可由模型改写的内容。

</details>

### 2. 工具很多怎么选？

<details><summary>对照要点</summary>

先按身份和任务裁剪，再按相关性召回，最后执行时复核。

</details>

### 3. 如何避免 hook 执行两次？

<details><summary>对照要点</summary>

按 operation ID 做幂等，区分仅观察 hook 与有副作用 hook。

</details>

## 自己验收

- [ ] 能指到本课源码，说明实际做法和教学扩展的分界。
- [ ] 能解释故意失败的字段，修正版实验通过。
- [ ] 录一段 60–90 秒回答：故障 → 决策 → 不变量 → 测法 → 剩余风险。用任意本地 Markdown 写这四项：`事故:`、`取舍:`、`证据:`、`边界:`，再运行 `python3 study.py review 10-tools --notes 你的复盘.md`。
