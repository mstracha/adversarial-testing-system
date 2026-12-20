"""Verify and replay the published TASK-019 r5 TCI evidence archive offline."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator  # type: ignore[import-untyped]

ROOT = Path(__file__).resolve().parents[1]
STUDY = ROOT / "studies" / "tci" / "virtual-time-r5"
EVIDENCE = STUDY / "evidence"
INVENTORY = STUDY / "evidence-sha256.json"
EMPTY_SHA256 = hashlib.sha256(b"").hexdigest()


def require(condition: bool, reason: str) -> None:
    if not condition:
        raise ValueError(reason)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_json(path: Path) -> Any:
    def unique(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        result = dict(pairs)
        require(len(result) == len(pairs), f"duplicate_key:{path.relative_to(ROOT)}")
        return result

    return json.loads(path.read_bytes(), object_pairs_hook=unique)


def canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode("utf-8")


def section_schema(schema: dict[str, Any], name: str) -> dict[str, Any]:
    return {
        "$schema": schema["$schema"],
        "$defs": schema["$defs"],
        "$ref": f"#/$defs/{name}",
    }


def verify_inventory() -> tuple[list[dict[str, str]], str]:
    inventory = read_json(INVENTORY)
    require(
        set(inventory) == {"format", "files"}
        and inventory["format"] == "ats-tci-evidence-inventory/1",
        "inventory_format",
    )
    rows = inventory["files"]
    require(isinstance(rows, list) and len(rows) > 0, "inventory_empty")
    listed = {row["path"] for row in rows}
    require(len(listed) == len(rows), "inventory_duplicate_path")
    actual = {
        path.relative_to(EVIDENCE).as_posix() for path in EVIDENCE.rglob("*") if path.is_file()
    }
    require(listed == actual, "inventory_file_set")
    for row in rows:
        require(set(row) == {"path", "sha256"}, "inventory_row")
        path = (EVIDENCE / row["path"]).resolve()
        require(path.is_relative_to(EVIDENCE.resolve()), "inventory_path_escape")
        require(sha256(path) == row["sha256"], f"inventory_digest:{row['path']}")
    return rows, hashlib.sha256(canonical(inventory)).hexdigest()


def main() -> None:
    _, evidence_root_digest = verify_inventory()
    qualification = read_json(EVIDENCE / "qualification-evidence.json")
    run = EVIDENCE / "production-campaign-003"
    plan = read_json(run / "campaign-plan.json")
    report = read_json(run / "campaign-results.json")
    receipt_manifest = read_json(run / "receipt-manifest.json")

    require(
        sha256(run / "campaign-plan.json") == qualification["campaign"]["plan_sha256"],
        "plan_digest",
    )
    require(
        sha256(run / "campaign-results.json") == qualification["campaign"]["results_sha256"],
        "results_digest",
    )
    require(
        sha256(run / "receipt-manifest.json")
        == qualification["campaign"]["receipt_manifest_sha256"],
        "receipt_manifest_digest",
    )
    require(plan["tci_commit"] == qualification["tci"]["commit"], "tci_commit")
    require(
        plan["bridge_executable_sha256"] == qualification["bridge"]["executable_sha256"],
        "bridge_digest",
    )

    schema = read_json(
        ROOT / "schemas" / "tci" / "virtual-time-result-v1.0.1-candidate.schema.json"
    )
    run_validator = Draft202012Validator(section_schema(schema, "run"))
    evidence_validator = Draft202012Validator(section_schema(schema, "evidence"))
    catalog = read_json(ROOT / "catalogs" / "tci" / "virtual-time-corpus.v2.json")
    expectations = {row["scenario_id"]: row["expectation"] for row in catalog["scenarios"]}

    receipts = receipt_manifest["receipts"]
    receipt_bindings = {row["path"]: row["sha256"] for row in receipts}
    require(len(receipts) == len(receipt_bindings) == 33, "receipt_count")
    actual_receipts = {
        path.relative_to(run).as_posix() for path in (run / "receipts").rglob("*.json")
    }
    require(set(receipt_bindings) == actual_receipts, "receipt_closure")

    referenced_children: set[Path] = set()
    replay_rows: list[dict[str, Any]] = []
    for case in report["results"]:
        scenario_id = case["scenario_id"]
        require(scenario_id in expectations, f"unknown_scenario:{scenario_id}")
        require(
            case["deterministic"] and case["exact_expectation_pass"], f"case_status:{scenario_id}"
        )
        require(
            [row["repetition"] for row in case["repetitions"]] == [1, 2, 3],
            f"repetitions:{scenario_id}",
        )
        child_digests: set[str] = set()
        for repetition in case["repetitions"]:
            child = (run / repetition["reference_child_path"]).resolve()
            require(
                child.is_relative_to(run.resolve()) and child.is_file(), f"child_path:{scenario_id}"
            )
            require(child not in referenced_children, f"child_duplicate:{scenario_id}")
            child_digest = sha256(child)
            require(
                child_digest == repetition["reference_child_sha256"], f"child_digest:{scenario_id}"
            )
            referenced_children.add(child)
            child_digests.add(child_digest)
            document = read_json(child)
            require(
                set(document) == {"contract_version", "run", "evidence"},
                f"child_members:{scenario_id}",
            )
            run_validator.validate(document["run"])
            evidence_validator.validate(document["evidence"])
            projection = {
                "process_disposition": "exited",
                "run_outcome": document["run"]["outcome"],
                "final_state": document["run"]["final_state"],
                "fault_reason": document["run"]["fault_reason"],
                "input_results": [row["result"] for row in document["evidence"]["input_telemetry"]],
            }
            require(projection == expectations[scenario_id], f"expectation:{scenario_id}")
            receipt_relative = f"receipts/{scenario_id}/repeat-{repetition['repetition']:02d}.json"
            receipt = run / receipt_relative
            require(
                sha256(receipt)
                == repetition["receipt_sha256"]
                == receipt_bindings[receipt_relative],
                f"receipt_digest:{scenario_id}",
            )
            receipt_document = read_json(receipt)
            require(
                receipt_document["cleanup_complete"]
                and receipt_document["sandbox_empty"]
                and receipt_document["residual_process_count"] == 0
                and receipt_document["residual_profile_count"] == 0
                and receipt_document["exit_code"] == 0
                and receipt_document["request_digest"] == repetition["request_sha256"]
                and receipt_document["stdout_sha256"] == child_digest
                and receipt_document["stderr_sha256"] == EMPTY_SHA256,
                f"receipt_admission:{scenario_id}",
            )
            replay_rows.append(
                {
                    "scenario_id": scenario_id,
                    "repetition": repetition["repetition"],
                    "child_sha256": child_digest,
                    "projection": projection,
                }
            )
        require(len(child_digests) == 1, f"nondeterministic:{scenario_id}")

    actual_children = set((run / "children").rglob("*.json"))
    require(referenced_children == actual_children and len(actual_children) == 33, "child_closure")
    expected_summary = {
        "clean_production_launches": 33,
        "deterministic_scenarios": 11,
        "exact_expectation_passes": 11,
        "harness_errors": 0,
        "nonempty_sandboxes": 0,
        "residual_processes": 0,
        "residual_profiles": 0,
        "retries": 0,
        "status": "passed",
        "stderr_nonempty": 0,
    }
    require(report["summary"] == expected_summary, "campaign_summary")
    print(
        json.dumps(
            {
                "status": "verified",
                "mode": "offline_retained_evidence_replay",
                "tci_commit": plan["tci_commit"],
                "bridge_executable_sha256": plan["bridge_executable_sha256"],
                "scenario_count": len(report["results"]),
                "repetition_count": len(replay_rows),
                "schema_valid_results": len(replay_rows),
                "cleanup_verified_receipts": len(receipt_bindings),
                "evidence_root_digest": evidence_root_digest,
                "replay_digest": hashlib.sha256(canonical(replay_rows)).hexdigest(),
                "summary": expected_summary,
            },
            sort_keys=True,
            separators=(",", ":"),
        )
    )


if __name__ == "__main__":
    main()
