"""Offline, scripted pending-documents walkthrough of the real runtime."""
import json
from unittest.mock import patch

from .case_loader import load_case
from .harness.serving import ServingHarnessSession


def offline_demo():
    case = load_case("claim_pending_docs_0142")
    skill = {"skill_name": "pending_docs_resolution"}
    actions = [
        {"type": "load_skills", **skill, "message": "先核对待补件状态。"},
        *[
            {"type": "load_action", **skill, "action_name": tool,
             "action_input": {}, "message": f"查询或记录：{tool}"}
            for tool in case.required_actions
        ],
        {"type": "respond", **skill,
         "message": "目前案件为待补件，缺少出院小结和住院发票原件。已在沙盒中生成补件提醒。"
                    "补齐后通常 3–5 个工作日进入审核，审核通过后通常 1–3 个工作日打款，"
                    "暂不能承诺具体到账日期。"},
    ]
    session = ServingHarnessSession(case)
    with patch("claim_sandbox.harness.serving.chat_json_detailed",
               side_effect=[{"data": action} for action in actions]), \
         patch("claim_sandbox.verifier.chat_json", return_value=None):
        return session.run_until_respond()


if __name__ == "__main__":
    run = offline_demo()
    print(json.dumps({
        "case_id": run.case.case_id,
        "reply": run.trajectory.assistant_reply.text,
        "audit": [entry.to_dict() for entry in run.trajectory.audit_log],
        "sandbox_writes": run.world_state_delta,
        "checks_passed": run.verifier.success,
    }, ensure_ascii=False, indent=2))
