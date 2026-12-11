# 保险理赔助手

理赔客服的工具调用沙盒。助手根据客户的问题选择业务技能，查询案件和保单，再决定是答复客户、发起补件还是转人工复核。仓库包含 12 个虚构案件和 20 张技能卡，覆盖待补件、部分赔付、拒赔争议和高风险复核。

## 🧾 项目背景

保险理赔是一类受业务规则约束的长程决策任务。案件事实需要多次查询才能补全，每次工具返回的证据都会影响接下来的判断。要让智能体持续处理同一案件，它得记住已经核实了什么、哪些操作已经执行，以及在当前权限下能把流程推进到哪一步。

用 Agentic RL 优化这类任务，难点在于最终处置的成败往往要到会话结束时才能判断，而决定结果的工具选择可能发生在几轮之前。这个项目把理赔流程做成可重复运行的沙盒，保留每一步的工具调用和状态变化。这样既能检查案件是否得到妥善处理，也能追溯是哪一步遗漏了必要动作。

### 模型怎样调用工具

案件存成 JSON，业务规则写在 Markdown 技能卡里。Python 会话程序先筛出当前案件适用的技能，再通过 Chat Completions 逐步向模型请求一个 JSON 动作。模型可以选技能（`load_skills`）、调用工具（`load_action`）或答复客户（`respond`）。具体使用哪个模型由 `FILL_THOUGHT_MODEL` 指定。

模型提出要发补件提醒时，会话程序检查当前技能的工具清单和调用次数，再把执行结果写进审计记录。如果同一会话再次请求相同的写操作，程序会拦截重复提交。见[会话实现](claim_sandbox/harness/serving.py)和[模拟工具](claim_sandbox/tools.py)。

### 批量评测和复盘

[`HarnessOrchestrator`](claim_sandbox/harness/orchestrator.py)可以把同一批案例交给不同的助手策略运行，逐案记录操作、得分和复盘规则。[导出模块](claim_sandbox/exporters.py)将运行轨迹转换为监督样本或强化学习轨迹。已有的轨迹文件也可交给[`verifier`](claim_sandbox/verifier.py)重新评分。

下面的命令用仓库内的案例跑一次批评测，导出的 JSONL 含完整案例与轨迹，可直接回放评分。若设了模型端点，批处理和复评都可调用该模型。

```bash
python3 -m claim_sandbox.batch --limit-cases 2 --output artifacts/rollouts.jsonl
python3 -m claim_sandbox.verifier --rollout-file artifacts/rollouts.jsonl --index 0
```

## 待补件示例

在仓库根目录运行，需要 Python 3.10+，仅依赖标准库。

```bash
python3 -m claim_sandbox.demo
```

示例案件 `claim_pending_docs_0142` 已收到身份证，还缺出院小结和住院发票原件。演示按预设顺序查询案件、已交材料、应交材料和审核时效，最后调用 `send_document_request`。输出的 `audit` 列出每次调用，`sandbox_writes.document_request_sent` 记录补件提醒是否写入本次会话。

[待补件技能卡](claim_sandbox/insurance_skills/pending_docs_resolution/SKILL.md)列出了允许执行的操作。[校验器](claim_sandbox/verifier.py)会逐项核对必需动作是否执行成功。例如，只在回复里说“已发送提醒”，这个用例仍会判为失败。

## 运行模型

将 `FILL_THOUGHT_MODEL` 设为服务端的模型名。端点需支持 Chat Completions 和 JSON 对象输出，需要鉴权时设置 `AIGC_APP_ID`。案件内容会随请求发往该端点。

```bash
export AIGC_BASE_URL=http://127.0.0.1:8000/v1
export FILL_THOUGHT_MODEL=your-model-id

python3 -m claim_sandbox.harness.serving --case-id claim_pending_docs_0142
python3 -m claim_sandbox.harness.regression --limit-cases 2
```

## 项目评测

完整项目在 500 条固定理赔案例上比较了两种策略。基线按固定规则查完案件再答复。Agentic RL 用整段处置的得分更新策略（GRPO），也用事后复盘整理出的规则（Hindsight Skill）给每一步工具调用打分，再将反馈蒸馏回模型（OPD）。仓库附带的 12 个案例用于沙盒回归。

| 指标 | 固定规则 | Agentic RL |
| --- | ---: | ---: |
| 处理准确率 | 82.8% | 91.9% |
| 必要动作完成率 | 78.6% | 90.7% |
| 幻觉率 | 9.4% | 2.3% |

上表沿用完整项目摘要中的数值。公开仓库提供了 12 个案例及其校验条件，500 案实验的逐案输出未随仓库发布。
