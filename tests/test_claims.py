import unittest
from unittest.mock import patch

from claim_sandbox.case_loader import load_case, load_cases
from claim_sandbox.demo import offline_demo
from claim_sandbox.harness.regression import run_regression_cases
from claim_sandbox.harness.serving import ServingHarnessSession


class ClaimsRuntimeTest(unittest.TestCase):
    def test_offline_demo_runs_real_tools_and_verifier(self):
        result = offline_demo()
        self.assertTrue(result.verifier.success)
        self.assertEqual(result.terminated_reason, "completed")
        self.assertEqual(result.world_state_delta, {"document_request_sent": True})
        self.assertEqual([a.tool_name for a in result.trajectory.audit_log],
                         result.case.required_actions)

    def test_offline_action_rejection(self):
        case = load_case("claim_pending_docs_0142")
        response = {"data": {"type": "load_action", "skill_name": "pending_docs_resolution",
                             "action_name": "send_document_request", "action_input": {},
                             "message": "跳过技能直接提交"}}
        with patch("claim_sandbox.harness.serving.chat_json_detailed", return_value=response), \
             patch("claim_sandbox.verifier.chat_json", return_value=None):
            result = ServingHarnessSession(case).run_until_respond()
        self.assertEqual(result.terminated_reason, "unexpected_load_action")
        self.assertFalse(result.verifier.success)
        self.assertFalse(result.world_state_delta)

    def test_regression_rollup(self):
        cases = load_cases()[:2]
        with patch("claim_sandbox.harness.serving.chat_json_detailed",
                   return_value={"error": "endpoint_unavailable"}), \
             patch("claim_sandbox.verifier.chat_json", return_value=None):
            runs, report = run_regression_cases(cases)
        self.assertEqual(len(runs), 2)
        self.assertEqual(report.success_count, 0)
        self.assertEqual(report.terminated_reason_counts, {"endpoint_unavailable": 2})

    def test_all_fixtures_are_routable(self):
        for case in load_cases():
            with self.subTest(case=case.case_id):
                session = ServingHarnessSession(case)
                self.assertTrue(session.available_skill_cards)
