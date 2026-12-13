# Agent Harness 面试实战｜以 rag_chatbot 为教材

给已有 AI 平台开发经验的人。按「事故 → 真实源码 → 确定性实验 → 反例 → 证据 → 面试追问」走，不需要从 Prompt、RAG 或框架 API 重学起。

组织方式参考 [domain-adapt 的分阶段、分单元、运行与验证](https://github.com/Bensonluo/domain-adapt/blob/5e04cfdd5fbf3a097ce8d7eb847cb39db9ca7a50/phase2/README.md)。每课都有 README、源码原文节选、失败与修正两种运行模式、动手题、3 道问答和更正记录。根目录索引负责进度、证据和验收。原仓未修改。

## 根据三份面经补充

先看 [题目对照与阅读顺序](interview/INTERVIEW_COVERAGE.md)。关键增补包括 [Coding Harness 深挖](interview/HARNESS_DEEP_DIVE.md)、[意图与 RAG](interview/INTENT_RAG_DEEP_DIVE.md)、[高德全栈场景](interview/AMAP_SCENARIOS.md)、[手写练习](interview/HANDWRITING.md) 和 [Coding Agent 教学实验](interview/CODING_LAB.md)。专题阅读和实验时间不含在下方 18 课的估算里。

## 现在开始

需 Python 3.10+，只用标准库。不需要模型 API key、Docker 或任何外部服务。Windows 可把命令中的 python3 换成 py -3。所有默认命令从本学习仓库根目录执行；可选的原仓命令在原仓自己的虚拟环境执行。

~~~bash
python3 study.py doctor
python3 study.py next --track sprint
python3 study.py show 05-receipts
python3 study.py lab 05-receipts --mode broken   # 故意失败，退出 1
python3 study.py lab 05-receipts                 # 修正版，退出 0
~~~

读完一课，用 [复盘模板](evidence/REVIEW_TEMPLATE.md) 写下自己的事故、取舍、证据、边界：

~~~bash
python3 study.py review 05-receipts --notes path/to/my-review.md
python3 study.py next --track sprint
~~~

原始实验产物保存到 evidence/runs/，包括 observed、expected、运行时间、代码指纹和通过状态。复盘只存摘要哈希及文件名，原笔记由你自己保留。全跑通过只证明代码实验，不会把个人学习状态标成已完成。

## 三种时间安排

- **只剩 2 小时：**做 05 回执、07 审批、16 行为评测，各限 25–30 分钟。剩余时间练公司 Toolshed/算法入驻与公开项目各一个 90 秒故事。先跑实验再看代码，不要求做扩展题。
- **Sprint 约 5 小时 55 分钟：**01 → 05 → 06 → 07 → 10 → 16 → 15 → 11。优先覆盖 Loop、恢复、Hook、Eval 和 MCP。
- **全覆盖约 12 小时 35 分钟 + 45 分钟模拟面：**按四阶段练完。学习时长是建议，不含原仓依赖安装。

| 阶段 | 命题 |
| --- | --- |
| [阶段 1：运行时](phase1-runtime/README.md) | Loop、上下文与压缩、Memory、预算/限流/超时 |
| [阶段 2：可靠执行](phase2-reliability/README.md) | 幂等、持久恢复、HITL、并发与 fencing、SSE |
| [阶段 3：权限与编排](phase3-boundaries/README.md) | Tools/Skills/Hooks、MCP、凭据边界、Sandbox、多 Agent、后台任务 |
| [阶段 4：评测与交付](phase4-eval/README.md) | Trace 归因、轨迹 Eval、人工校准、质量/成本/发布门禁 |

## 常用命令

~~~bash
python3 study.py list --track full
python3 study.py source 05-receipts                        # 打印固定 commit 的 GitHub 源码链接
python3 study.py source 05-receipts --repo ../rag_chatbot # 本地可选：只读 git show
python3 study.py lab all
python3 study.py gate --labs-only                        # 只查实验
python3 study.py gate --track sprint                      # 实验 + 本人复盘登记
python3 study.py mock --track sprint --seed 42 --count 8  # 不显示答案
python3 study.py mock --track sprint --seed 42 --count 8 --answers
python3 -m unittest discover -s tests -v
~~~

- [54 道面试题索引](interview/QUESTION_BANK.md)｜[45 分钟模拟面](interview/CAPSTONE.md)｜[白板速查](interview/CASE_MAP.md)
- [课程与运行索引](curriculum.json)｜[证据范围及核验记录](EVIDENCE.md)
- 如不想改原笔记，使用 --state-dir 路径参数（放在子命令之前）隔离不同轮次的结果。

## 面试别混淆三种证据

1. **公开仓库实现：**固定在 [rag_chatbot be1de72](https://github.com/Bensonluo/rag_chatbot/commit/be1de72ee7ee0e66bc261d2df7ec9d949194013a)。商品、下单与支付是模拟业务；框架、存储、回执与工程边界可按源码讨论。
2. **独立学习实验：**故障是合成输入。第 06 课真的终止一个本地教学子进程，但未测试线上跨机器故障。沙箱课只验证启动策略配置，不创建 Docker/E2B/Firecracker 沙箱，不执行不可信代码。
3. **生产工作：**用本人做过的公司 Toolshed、平台入驻、Memory、运行治理讲个人职责与实际观测。没有实际运行的组件或指标不写成生产实绩。

练习过程中发现误解，写到对应课的 CORRECTIONS.md，附反例或运行记录。
