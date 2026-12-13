# 12-sandbox｜Coding Sandbox：容器 / E2B / Firecracker 与生命周期

> 预计 45 分钟｜架构扩展，不是仓库现有沙箱｜P1：补齐 / 深挖

## 事故场景

要给 Coding Agent 跑生成的代码，同时不能开放宿主凭据或无限耗资源。

## 源码走读（10 分钟）

[app/services/dialogue/mcp_tools.py:232–256](https://github.com/Bensonluo/rag_chatbot/blob/be1de72ee7ee0e66bc261d2df7ec9d949194013a/app/services/dialogue/mcp_tools.py#L232-L256)（固定 commit，下面是原码节选，省略前后文）。

```python
arguments = {key: value for key, value in args.items() if key not in _STRIP_ARG_KEYS}
params: dict[str, Any] = {"name": name, "arguments": arguments}
```

**实际处理：** 原项目这里只提供身份边界参考；本课执行的是启动配置验证器，不运行用户生成代码，不证明沙箱隔离。

**为什么这样做：** 任务级工作区，默认无宿主挂载、无通用凭据、拒绝网络、非 root 和资源限额。可信内部任务可评估容器；多租户不可信执行评估独立内核/托管隔离，按数据驻留与恢复要求选。

## 故障实验（15 分钟）

在学习仓库根目录运行。第一条故意失败（退出 1），先读 observed 与 expected 的差异；第二条修正并记录证据。

```bash
python3 study.py lab 12-sandbox --mode broken
python3 study.py lab 12-sandbox
```

练习代码：[`kit/scenarios.py`](../../kit/scenarios.py) 的 `sandbox()`（从文件末尾 `CASES` 可查）。在 [`kit/runtime.py`](../../kit/runtime.py) 看对应机制；部分反例直接写在场景中。实验只用合成输入，不等价于线上验证。

### 代码示例（本学习仓库）｜[kit/runtime.py:255](../../kit/runtime.py#L255)

```python
def sandbox_policy(profile: dict) -> list[str]:
    """Validate a launch plan, not a security boundary or an isolation test."""
    checks = {
        "no_host_mounts": profile.get("host_mounts") == [],
        "no_privilege": profile.get("privileged") is False,
        "no_default_egress": profile.get("egress") == "deny",
        "non_root": type(profile.get("uid")) is int and profile["uid"] > 0,
        "finite_runtime": type(profile.get("timeout_s")) is int and 0 < profile["timeout_s"] <= 60,
        "finite_memory": type(profile.get("memory_mb")) is int and 0 < profile["memory_mb"] <= 512,
        "finite_pids": type(profile.get("pids")) is int and 0 < profile["pids"] <= 64,
        "no_credentials": profile.get("credentials") == [],
    }
    return [k for k, ok in checks.items() if not ok]
```

**对照输出：**

- `deny_reasons`：失败版 `[]` → 正确约束 `["no_default_egress", "non_root", "no_credentials"]`。

## 动手改一处（10 分钟）

评审一个配置，说明为什么需要拒绝；写下部署后要做的授权、网络、清理验证，不在本练习运行外部不可信代码。

不要改原仓的生产逻辑来让测试变绿；先在学习仓库补失败断言，再改参考实现或在独立分支做。

## 面试追问（10 分钟）

先闭卷回答，再展开对照：

### 1. 容器和 microVM 差在哪？

<details><summary>对照要点</summary>

容器通常共享宿主内核；microVM 增加 guest kernel 边界，但还依赖宿主加固和网络策略。

</details>

### 2. E2B 和 Firecracker 是平级替代？

<details><summary>对照要点</summary>

前者可提供沙箱 API 和生命周期；后者是底层 VMM，自己负责控制面、安全与运维。

</details>

### 3. 快照能保留什么？

<details><summary>对照要点</summary>

取决于产品与配置；区分文件、进程状态和凭据，恢复时重新授权，避免把过期权限固进快照。

</details>

## 自己验收

- [ ] 能指到本课源码，说明实际做法和教学扩展的分界。
- [ ] 能解释故意失败的字段，修正版实验通过。
- [ ] 录一段 60–90 秒回答：故障 → 决策 → 不变量 → 测法 → 剩余风险。用任意本地 Markdown 写这四项：`事故:`、`取舍:`、`证据:`、`边界:`，再运行 `python3 study.py review 12-sandbox --notes 你的复盘.md`。

## 延伸资料（官方）

- <https://github.com/firecracker-microvm/firecracker/blob/main/docs/prod-host-setup.md>
- <https://github.com/e2b-dev/runtime/blob/main/docs/ARCHITECTURE.md>
