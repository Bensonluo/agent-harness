# 11-mcp｜MCP：身份边界、凭据隔离和最小授权

> 预计 45 分钟｜真实链路 + 教学扩展｜P0：面试速成

## 事故场景

两个工具连不同资源服务器。给 A 的 token 被错误送给 B，或被跨租户复用。

## 源码走读（10 分钟）

[app/services/dialogue/mcp_tools.py:232–256](https://github.com/Bensonluo/rag_chatbot/blob/be1de72ee7ee0e66bc261d2df7ec9d949194013a/app/services/dialogue/mcp_tools.py#L232-L256)（固定 commit，下面是原码节选，省略前后文）。

```python
arguments = {key: value for key, value in args.items() if key not in _STRIP_ARG_KEYS}
params: dict[str, Any] = {"name": name, "arguments": arguments}
if write:
    action_key = args.get("_durable_action_id")
    params["idempotencyKey"] = (
        action_key
        if isinstance(action_key, str) and action_key
        else _derive_idempotency_key(
            user_id=args.get("user_id"), name=name, arguments=arguments
        )
```

**实际处理：** 项目 HTTP JSON-RPC 适配器剥掉内部身份字段并使用受信 action ID；教学 broker 用假句柄模拟 tenant/audience/scope/expiry 检查。没有实现 OAuth。

**为什么这样做：** 由运行时决定资源、audience 和最小 scope，在受信调用端附短期凭据；模型、工具返回、日志和沙箱都不持有通用密钥。外部服务独立验证。

## 故障实验（15 分钟）

在学习仓库根目录运行。第一条故意失败（退出 1），先读 observed 与 expected 的差异；第二条修正并记录证据。

```bash
python3 study.py lab 11-mcp --mode broken
python3 study.py lab 11-mcp
```

练习代码：[`kit/scenarios.py`](../../kit/scenarios.py) 的 `mcp()`（从文件末尾 `CASES` 可查）。在 [`kit/runtime.py`](../../kit/runtime.py) 看对应机制；部分反例直接写在场景中。实验只用合成输入，不等价于线上验证。

**原仓测试入口（选做）：** 在 `rag_chatbot` 仓库根目录、该项目自己的测试环境里跑。下列不属于离线门禁。

```bash
python -m pytest --no-cov -q app/tests/unit/services/dialogue/test_mcp_tools.py::TestIdempotencyKey::test_forged_key_args_never_reach_the_wire
```

### 代码示例（本学习仓库）｜[kit/runtime.py:249](../../kit/runtime.py#L249)

```python
def broker(grant: Capability, tenant: str, audience: str, scope: str, now: int) -> str | None:
    if (grant.tenant, grant.audience, grant.scope) != (tenant, audience, scope) or now >= grant.expires:
        return None
    return grant.handle
```

**对照输出：**

- `other_audience`：失败版 `true` → 正确约束 `false`。
- `other_tenant`：失败版 `true` → 正确约束 `false`。
- `expired`：失败版 `true` → 正确约束 `false`。

## 动手改一处（10 分钟）

加入错误 scope、token 过期和跨 tenant 负例；检查结果文件不包含假句柄值。

不要改原仓的生产逻辑来让测试变绿；先在学习仓库补失败断言，再改参考实现或在独立分支做。

## 面试追问（10 分钟）

先闭卷回答，再展开对照：

### 1. MCP 就等于 OAuth 吗？

<details><summary>对照要点</summary>

不是。MCP 定义工具协议；传输和授权部署有各自契约，远程 HTTP 必须按服务的授权实现核实。

</details>

### 2. idempotencyKey 能保证去重吗？

<details><summary>对照要点</summary>

只有供应商明确实现作用域、冲突与保留期才算。

</details>

### 3. JSON-RPC 的 id 和业务 key 差别？

<details><summary>对照要点</summary>

id 关联一次请求/响应，业务 key 关联跨多次传输的同一逻辑动作。

</details>

## 自己验收

- [ ] 能指到本课源码，说明实际做法和教学扩展的分界。
- [ ] 能解释故意失败的字段，修正版实验通过。
- [ ] 录一段 60–90 秒回答：故障 → 决策 → 不变量 → 测法 → 剩余风险。用任意本地 Markdown 写这四项：`事故:`、`取舍:`、`证据:`、`边界:`，再运行 `python3 study.py review 11-mcp --notes 你的复盘.md`。

## 延伸资料（官方）

- <https://modelcontextprotocol.io/specification/latest/basic/security_best_practices>
