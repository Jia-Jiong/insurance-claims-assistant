# 保险理赔助手

理赔客服的工具调用沙盒。助手根据客户的问题选择业务技能，查询案件和保单，再决定是答复客户、发起补件还是转人工复核。仓库包含 12 个虚构案件和 20 张技能卡，覆盖待补件、部分赔付、拒赔争议和高风险复核。

## 🧾 项目背景

在[部分赔付案例](claim_sandbox/cases/claim_partial_payment_0416.json)里，客户问的是“住院花了 4500，为什么只赔了 3000”。要解释这 1500 元的差额，客服得先看赔付明细，再核对保单条款。换成[票据日期有冲突的案件](claim_sandbox/cases/claim_high_risk_review_0308.json)，需要做的则是查明卡在哪个环节，按规则转给人工核赔。这两种情况都能用文字作答，但可以据此执行的操作不同。

### 模型怎样调用工具

案件存成 JSON，业务规则写在 Markdown 技能卡里。Python 会话程序先筛出当前案件适用的技能，再通过 Chat Completions 逐步向模型请求一个 JSON 动作。模型可以选技能（`load_skills`）、调用工具（`load_action`）或答复客户（`respond`）。具体使用哪个模型由 `FILL_THOUGHT_MODEL` 指定。

模型提出要发补件提醒时，会话程序检查当前技能的工具清单和调用次数，再把执行结果写进审计记录。如果同一会话再次请求相同的写操作，程序会拦截重复提交。见[会话实现](claim_sandbox/harness/serving.py)和[模拟工具](claim_sandbox/tools.py)。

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
