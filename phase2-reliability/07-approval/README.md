# 07-approval｜HITL：旧审批、改价、角色撤销及重复确认

> 预计 40 分钟｜真实链路 + 教学扩展｜P0：面试速成

## 事故场景

报价改价、超时、操作者权限变化；用户点了旧卡片。

## 源码走读（10 分钟）

[app/services/commerce/service.py:711–735](https://github.com/Bensonluo/rag_chatbot/blob/be1de72ee7ee0e66bc261d2df7ec9d949194013a/app/services/commerce/service.py#L711-L735)（固定 commit，下面是原码节选，省略前后文）。

```python
self._version(row, expected_version)
if as_utc(confirmation.expires_at) <= as_utc(self.clock()):
    raise ConflictError("报价已过期，请重新试算并确认")
if (
    row.stage != "quoted"
    or row.confirmation_id != confirmation.id
    or confirmation.purchase_version != row.version
    or confirmation.generation != row.generation
):
    raise ConflictError("结算内容已变化，请重新确认")
```

**实际处理：** 项目绑定确认对象、购买版本、generation、有效期；重复已消费确认回查状态。实验额外演示执行时重校 actor、target 和权限。

**为什么这样做：** 绑定操作者、动作、参数摘要、版本、时效；展示与执行都校验；用条件更新消费同一份审批。下一次明确新授权才产生新操作。

## 故障实验（15 分钟）

在学习仓库根目录运行。第一条故意失败（退出 1），先读 observed 与 expected 的差异；第二条修正并记录证据。

```bash
python3 study.py lab 07-approval --mode broken
python3 study.py lab 07-approval
```

练习代码：[`kit/scenarios.py`](../../kit/scenarios.py) 的 `approval()`（从文件末尾 `CASES` 可查）。在 [`kit/runtime.py`](../../kit/runtime.py) 看对应机制；部分反例直接写在场景中。实验只用合成输入，不等价于线上验证。

**原仓测试入口（选做）：** 在 `rag_chatbot` 仓库根目录、该项目自己的测试环境里跑。下列不属于离线门禁。

```bash
python -m pytest --no-cov -q app/tests/evaluation/test_guest_commerce_flow.py::test_expired_quote_requires_new_quote_and_agent_confirmation
```

### 代码示例（本学习仓库）｜[kit/runtime.py:200](../../kit/runtime.py#L200)

```python
def may_commit(approval: Approval, *, tenant: str, actor: str, tool: str,
               target: str, version: int, arguments: dict, now: int,
               permission: bool) -> bool:
    return (approval.approved and permission and now < approval.expires
            and (approval.tenant, approval.actor, approval.tool, approval.target,
                 approval.version, approval.fingerprint)
            == (tenant, actor, tool, target, version, digest(arguments)))
```

**对照输出：**

- `stale`：失败版 `true` → 正确约束 `false`。
- `expired`：失败版 `true` → 正确约束 `false`。
- `changed_amount`：失败版 `true` → 正确约束 `false`。
- `revoked`：失败版 `true` → 正确约束 `false`。
- `other_actor`：失败版 `true` → 正确约束 `false`。

## 动手改一处（5 分钟）

再加三个负例：tenant 改变、动作名改变、确认缺失。

不要改原仓的生产逻辑来让测试变绿；先在学习仓库补失败断言，再改参考实现或在独立分支做。

## 面试追问（10 分钟）

先闭卷回答，再展开对照：

### 1. 模型说用户同意能不能执行？

<details><summary>对照要点</summary>

不能。确认、资源授权、业务约束和调用是独立门。

</details>

### 2. 审批后部署新工具怎么办？

<details><summary>对照要点</summary>

对审批绑定 schema 或 intent 版本；不兼容则拒绝重确认。

</details>

### 3. 确认和金额检查顺序？

<details><summary>对照要点</summary>

执行前用同一份不可变报价；真正写前在拥有业务事务的一侧验证库存、价格与版本。

</details>

## 自己验收

- [ ] 能指到本课源码，说明实际做法和教学扩展的分界。
- [ ] 能解释故意失败的字段，修正版实验通过。
- [ ] 录一段 60–90 秒回答：故障 → 决策 → 不变量 → 测法 → 剩余风险。用任意本地 Markdown 写这四项：`事故:`、`取舍:`、`证据:`、`边界:`，再运行 `python3 study.py review 07-approval --notes 你的复盘.md`。
