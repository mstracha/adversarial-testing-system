"""Verify a sealed B05 evidence directory without executing its bridge."""

from __future__ import annotations

import argparse
import re
from itertools import islice
from pathlib import Path
from typing import Any

from adversarial_testing.adapters.tci.contract import (
    MAX_STDIN_BYTES,
    MAX_STDOUT_BYTES,
    load_strict_json,
    validate_request_bytes,
)
from adversarial_testing.schema.canonical import canonical_bytes
from tools.reproduce_tci_virtual_time import (
    BUILD_BINDINGS,
    FORMAT,
    MAX_RECORD_BYTES,
    REPETITIONS,
    ROOT,
    RUNNER,
    SCENARIO_COUNT,
    B05Parser,
    absolute_local,
    admitted_slot,
    check_child,
    expected_request,
    failure_code,
    is_reparse,
    plan_record,
    prepare_inputs,
    read_bounded,
    require,
    result_sections,
    runner_digest,
    sha256,
    started_slot,
    success_receipt,
)


def check_inventory(root: Path, expected: set[str], code: str) -> None:
    names = {entry.name for entry in islice(root.iterdir(), len(expected) + 1)}
    require(names == expected, code)


def approved_runner_digest(commit: str, exported_digest: str | None) -> str:
    if exported_digest is None:
        return runner_digest(commit)
    require(re.fullmatch("[0-9a-f]{40}", commit) is not None, "ats_revision_format")
    require(re.fullmatch("[0-9a-f]{64}", exported_digest) is not None, "runner_digest_format")
    runner = read_bounded(absolute_local(ROOT / RUNNER))
    require(sha256(runner) == exported_digest, "exported_runner_identity")
    return exported_digest


def verify(args: argparse.Namespace) -> dict[str, Any]:
    root = absolute_local(args.evidence)
    require(root.is_dir(), "evidence_directory")
    require(
        all(
            re.fullmatch("[0-9a-f]{64}", value) is not None
            for value in (args.bridge_sha256, args.receipt_sha256)
        ),
        "approval_digest_format",
    )
    plan_bytes = read_bounded(root / "plan.json")
    plan = load_strict_json(plan_bytes, max_bytes=MAX_RECORD_BYTES)
    require(isinstance(plan, dict) and plan.get("format") == FORMAT, "unsupported_evidence_format")
    run_id, build = plan.get("run_id"), plan.get("build_bindings")
    require(
        isinstance(run_id, str) and re.fullmatch("[0-9a-f]{32}", run_id) is not None, "plan_run_id"
    )
    require(
        isinstance(build, dict)
        and set(build) == set(BUILD_BINDINGS)
        and all(
            isinstance(digest, str) and re.fullmatch("[0-9a-f]{64}", digest) is not None
            for digest in build.values()
        ),
        "plan_build_bindings",
    )
    require(
        plan_bytes
        == canonical_bytes(
            plan_record(
                run_id,
                args.ats_commit,
                approved_runner_digest(args.ats_commit, args.exported_runner_sha256),
                args.bridge_sha256,
                build,
            )
        ),
        "plan_identity",
    )
    plan_sha256 = sha256(plan_bytes)
    receipt = read_bounded(root / "receipt.json")
    require(sha256(receipt) == args.receipt_sha256, "receipt_identity")
    check_inventory(root, {"plan.json", "receipt.json", "launches"}, "evidence_inventory")
    capture = root / "launches"
    require(not is_reparse(capture) and capture.is_dir(), "launch_inventory")
    scenarios, template = prepare_inputs()
    sections = result_sections()
    expected_files = {
        f"{index:02d}-{repetition:02d}.{kind}.json"
        for index in range(1, SCENARIO_COUNT + 1)
        for repetition in range(1, REPETITIONS + 1)
        for kind in ("request", "armed", "child", "admitted")
    }
    check_inventory(capture, expected_files, "launch_inventory")

    bindings = []
    replay = []
    for index, case in enumerate(scenarios, 1):
        child_digests = set()
        for repetition in range(1, REPETITIONS + 1):
            slot = f"{index:02d}-{repetition:02d}"
            request_bytes = read_bounded(capture / f"{slot}.request.json", MAX_STDIN_BYTES)
            request = validate_request_bytes(request_bytes)
            expected = expected_request(template, case, plan, slot)
            require(request.canonical == request_bytes == expected.canonical, "request_bytes")
            armed = read_bounded(capture / f"{slot}.armed.json")
            require(
                armed
                == canonical_bytes(
                    started_slot(
                        plan_sha256,
                        slot,
                        case["scenario_id"],
                        repetition,
                        request.digest,
                    )
                ),
                "slot_armed",
            )
            armed_digest = sha256(armed)
            child = read_bounded(capture / f"{slot}.child.json", MAX_STDOUT_BYTES)
            check_child(child, case["expectation"], sections)
            child_digest = sha256(child)
            child_digests.add(child_digest)
            admitted = read_bounded(capture / f"{slot}.admitted.json")
            require(
                admitted == canonical_bytes(admitted_slot(armed_digest, child_digest)),
                "slot_admitted",
            )
            bindings.append(
                {
                    "slot": slot,
                    "request_sha256": request.digest,
                    "child_sha256": child_digest,
                    "armed_sha256": armed_digest,
                    "admitted_sha256": sha256(admitted),
                }
            )
            replay.append(
                {
                    "slot": slot,
                    "scenario": case["scenario_id"],
                    "child_sha256": child_digest,
                    "expectation": case["expectation"],
                }
            )
        require(len(child_digests) == 1, "nondeterministic_scenario")

    expected_receipt = success_receipt(plan_sha256, bindings)
    require(receipt == canonical_bytes(expected_receipt), "receipt_closure")
    return {
        "status": "verified",
        "ats_commit": args.ats_commit,
        "bridge_sha256": args.bridge_sha256,
        "receipt_sha256": args.receipt_sha256,
        "evidence_sha256": expected_receipt["evidence_sha256"],
        "replay_sha256": sha256(canonical_bytes(replay)),
        "admitted_launches": len(bindings),
        "deterministic_scenarios": len(scenarios),
    }


def main() -> None:
    parser = B05Parser(description=__doc__)
    parser.add_argument("--evidence", required=True, type=Path)
    parser.add_argument("--ats-commit", required=True)
    parser.add_argument("--bridge-sha256", required=True)
    parser.add_argument("--receipt-sha256", required=True)
    parser.add_argument(
        "--exported-runner-sha256",
        help="Independently approved runner SHA-256 for a standalone source export without Git history",
    )
    args = parser.parse_args()
    try:
        print(canonical_bytes(verify(args)).decode())
    except (Exception, KeyboardInterrupt) as exc:  # noqa: BLE001
        # Evidence is untrusted and a dependency exception can contain payload or host details.
        parser.exit(1, f"B05 verification stopped: {failure_code(exc, 'verification_failure')}\n")


if __name__ == "__main__":
    main()
