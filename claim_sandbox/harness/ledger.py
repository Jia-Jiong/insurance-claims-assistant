from typing import Any, Dict

from ..schemas import CaseSpec, Trajectory, VerifierResult


def build_reward_ledger_row(
    case: CaseSpec,
    agent_name: str,
    trajectory: Trajectory,
    verifier: VerifierResult,
) -> Dict[str, Any]:
    return {
        "case_id": case.case_id,
        "family": case.family,
        "difficulty": case.difficulty,
        "agent": agent_name,
        "expected_disposition": verifier.expected_disposition,
        "predicted_disposition": verifier.predicted_disposition,
        "selected_skills": trajectory.selected_skills,
        "hard_guardrails": verifier.hard_guardrails,
        "soft_penalties": verifier.soft_penalties,
        "reward_components": verifier.reward_components,
        "data_quality": verifier.data_quality,
        "reward": verifier.reward,
        "success": verifier.success,
    }
