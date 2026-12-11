"""Run multiple sandbox policies and export replayable case trajectories."""

import argparse
import json
from dataclasses import asdict
from pathlib import Path

from .case_loader import load_cases, load_cases_from_dir
from .llm_agents import AGENT_PROFILES
from .orchestrator import HarnessOrchestrator


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases-dir", type=Path, help="Directory of case JSON files")
    parser.add_argument("--agents", nargs="+", choices=sorted(AGENT_PROFILES),
                        default=["rule_based"])
    parser.add_argument("--limit-cases", type=int)
    parser.add_argument("--output", type=Path, required=True, help="New replay JSONL file")
    args = parser.parse_args()
    if args.limit_cases is not None and args.limit_cases <= 0:
        parser.error("--limit-cases must be positive")
    if len(set(args.agents)) != len(args.agents):
        parser.error("Provide each agent profile at most once")
    if args.output.exists():
        parser.error(f"Output already exists: {args.output}")
    if args.cases_dir is not None and not args.cases_dir.is_dir():
        parser.error(f"Case directory not found: {args.cases_dir}")

    cases = load_cases_from_dir(args.cases_dir) if args.cases_dir else load_cases()
    cases = cases[:args.limit_cases]
    if not cases:
        parser.error("No cases to run")
    if len({case.case_id for case in cases}) != len(cases):
        parser.error("Case IDs must be unique")
    orchestrator = HarnessOrchestrator()
    runs = orchestrator.run_batch(cases, args.agents)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as stream:
        for run in runs:
            record = {"case": asdict(run.case), **run.trajectory_record}
            stream.write(json.dumps(record, ensure_ascii=False) + "\n")
    print(json.dumps(asdict(orchestrator.summarize_runs(runs)), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
