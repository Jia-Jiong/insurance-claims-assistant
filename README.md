# 保险理赔助手 · Insurance Claims Assistant

用于演示理赔客服如何根据案件状态选技能、查证据、调用工具并给出可追溯的回复。覆盖待补件、部分赔付、拒赔争议、高风险人工复核。仓库内含 12 个虚构场景和 20 张业务技能卡，所有写操作只修改本次沙盒会话，不连接保险公司的系统。

## 60 秒运行

使用 Python 3.10 或更新版本，仅依赖标准库。从仓库根目录执行：

```bash
python3 -m claim_sandbox.demo
python3 -m unittest discover -s tests -v
```

离线演示用预设模型动作经过真实的会话运行时，依次读取案件、对比材料、核对时效、记录补件提醒，并输出工具审计和校验结果。它不调用模型，也不代表模型本身的表现。

## 接入模型

```bash
export AIGC_BASE_URL=http://127.0.0.1:8000/v1
export FILL_THOUGHT_MODEL=your-model-id
# 如端点需要鉴权，请在本机环境中设置 AIGC_APP_ID。
python3 -m claim_sandbox.harness.serving --case-id claim_pending_docs_0142
python3 -m claim_sandbox.harness.regression --limit-cases 2
```

模型端点需支持 OpenAI 兼容的 Chat Completions 和 JSON 对象输出。未配置端点时，运行时返回保守兜底而不是编造业务结论。

| 模块 | 用途 |
| --- | --- |
| `skill_router.py` / `insurance_skills/` | 将理赔场景映射到技能卡、工具白名单和业务约束 |
| `harness/serving.py` | 技能加载 → 工具调用 → 回复；校验动作、限制工具预算、缓存读调用并拦截相同的重复写调用 |
| `tools.py` | 用案件快照模拟读写，保留本次会话的状态变化 |
| `verifier.py` / `harness/regression.py` | 检查处理结论、必需操作和守卫规则，汇总回归结果 |

这是原型沙盒，不用于真实定损、拒赔、赔付或到账承诺。接入外部模型时，提示及评测输入会发往你配置的模型端点；请勿使用真实客户资料。
