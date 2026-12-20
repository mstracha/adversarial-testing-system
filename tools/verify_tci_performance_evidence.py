"""Verify the compact evidence inputs for the TCI performance report."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
STUDY = ROOT / "studies" / "tci" / "performance"
EVIDENCE = STUDY / "evidence"
INVENTORY = STUDY / "evidence-sha256.json"


def require(condition: bool, reason: str) -> None:
    if not condition:
        raise ValueError(reason)


def canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode("utf-8")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_json(path: Path) -> Any:
    def unique(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        result = dict(pairs)
        require(len(result) == len(pairs), f"duplicate_key:{path.relative_to(ROOT)}")
        return result

    return json.loads(path.read_bytes(), object_pairs_hook=unique)


def main() -> None:
    inventory = read_json(INVENTORY)
    require(
        set(inventory) == {"format", "files"}
        and inventory["format"] == "ats-tci-performance-evidence-inventory/1",
        "inventory_format",
    )
    rows = inventory["files"]
    listed = {row["path"] for row in rows}
    require(len(listed) == len(rows), "inventory_duplicate_path")
    actual = {
        path.relative_to(EVIDENCE).as_posix() for path in EVIDENCE.rglob("*") if path.is_file()
    }
    require(listed == actual, "inventory_file_set")
    total_bytes = 0
    for row in rows:
        require(set(row) == {"path", "sha256"}, "inventory_row")
        path = (EVIDENCE / row["path"]).resolve()
        require(path.is_relative_to(EVIDENCE.resolve()), "inventory_path_escape")
        require(sha256(path) == row["sha256"], f"inventory_digest:{row['path']}")
        read_json(path)
        total_bytes += path.stat().st_size

    summaries = sorted(EVIDENCE.rglob("summary.json"))
    require(len(summaries) == 24, "summary_count")
    campaign_rows: list[dict[str, Any]] = []
    for summary_path in summaries:
        summary = read_json(summary_path)
        relative = summary_path.relative_to(EVIDENCE).as_posix()
        campaign_rows.append(
            {
                "path": relative,
                "campaign_id": summary.get("campaign_id", relative),
                "status": summary.get("status", "recorded"),
                "source_commit": summary.get("source_commit"),
                "launch_count": summary.get("launch_count"),
                "residual_profiles": summary.get("residual_profiles"),
                "residual_sandboxes": summary.get("residual_sandboxes"),
            }
        )

    print(
        json.dumps(
            {
                "status": "verified",
                "mode": "offline_compact_performance_evidence",
                "file_count": len(rows),
                "summary_count": len(summaries),
                "byte_count": total_bytes,
                "evidence_root_digest": hashlib.sha256(canonical(inventory)).hexdigest(),
                "campaign_index_digest": hashlib.sha256(canonical(campaign_rows)).hexdigest(),
                "campaigns": campaign_rows,
                "scope": "immutable plans, schedules, matrices, execution records, launch ledgers, analyses, and summaries",
            },
            sort_keys=True,
            separators=(",", ":"),
        )
    )


if __name__ == "__main__":
    main()
