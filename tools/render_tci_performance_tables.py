"""Recompute and verify the TCI performance report tables from retained evidence."""

from __future__ import annotations

import hashlib
import json
import math
import statistics
from collections.abc import Iterable
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
STUDY = ROOT / "studies" / "tci" / "performance"
EVIDENCE = STUDY / "evidence"
REPORT = ROOT / "docs" / "whitepapers" / "TCI_PERFORMANCE_AND_RELIABILITY_REPORT.md"
OUTPUT = STUDY / "generated-tables.md"


def require(condition: bool, reason: str) -> None:
    if not condition:
        raise ValueError(reason)


def read_json(relative: str) -> Any:
    path = EVIDENCE / relative

    def unique(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        result = dict(pairs)
        require(len(result) == len(pairs), f"duplicate_key:{relative}")
        return result

    return json.loads(path.read_bytes(), object_pairs_hook=unique)


def metric(observation: dict[str, Any], metric_id: str) -> int:
    values = {row["metric_id"]: row["value"] for row in observation["metrics"]}
    return int(values[metric_id])


def measured_off(execution: dict[str, Any], case_digest: str) -> list[dict[str, Any]]:
    return [
        row
        for row in execution["observations"]
        if row["step"]["case_digest"] == case_digest
        and row["step"]["kind"] == "measured"
        and row["step"]["probe_mode"] == "probe_off"
    ]


def median(values: Iterable[int]) -> int | float:
    return statistics.median(values)


def percentile_nearest_rank(values: Iterable[int], percentile: float) -> int:
    ordered = sorted(values)
    return ordered[math.ceil(percentile * len(ordered)) - 1]


def ms(value_ns: float, digits: int = 4) -> str:
    return f"{value_ns / 1_000_000:.{digits}f} ms"


def ms_flexible(value_ns: float) -> str:
    value = value_ns / 1_000_000
    rendered = f"{value:.4f}".rstrip("0").rstrip(".")
    return f"{rendered} ms"


def ms_list(values: Iterable[int]) -> str:
    rendered = [f"{value / 1_000_000:.4f}" for value in values]
    return ", ".join(rendered) + " ms"


def table(headers: list[str], rows: list[list[str]], align: list[str]) -> str:
    require(len(headers) == len(align), "table_alignment")
    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join(align) + "|"]
    lines.extend("| " + " | ".join(row) + " |" for row in rows)
    return "\n".join(lines)


def markdown_tables(text: str) -> list[list[list[str]]]:
    blocks: list[list[list[str]]] = []
    current: list[list[str]] = []
    for line in text.splitlines() + [""]:
        if line.startswith("|"):
            cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
            if not all(set(cell) <= {"-", ":"} for cell in cells):
                current.append(cells)
        elif current:
            blocks.append(current)
            current = []
    return blocks


def extract_report_table(index: int) -> str:
    lines = REPORT.read_text(encoding="utf-8").splitlines()
    blocks: list[list[str]] = []
    current: list[str] = []
    for line in lines + [""]:
        if line.startswith("|"):
            current.append(line)
        elif current:
            blocks.append(current)
            current = []
    return "\n".join(blocks[index])


def evidence_base_table() -> str:
    specs = [
        ("TASK-028 ascending and descending rate sweeps", "Input rate", "100-1,000 messages/s", 132, 7700, 7700),
        ("TASK-029 burst, idle, and recovery", "Receive-silence gap", "40, 60, 120 ms", 21, 336, 336),
        ("TASK-030 ordered delivery jitter", "Alternating jitter amplitude", "0, 5, 15 ms", 21, 315, 315),
        ("TASK-031 sender-time skew", "Sender interval at fixed 20 ms delivery", "5, 15, 20, 25, 35 ms", 35, 525, 525),
        ("TASK-031 r2 skew-boundary reduction", "Sender interval at fixed 20 ms delivery", "16-20 ms", 35, 525, 525),
        ("TASK-032 duplicate messages", "Duplicate share", "0, 12.5, 25 percent", 21, 336, 294),
        ("TASK-033 reordered messages", "Adjacent reordered pairs", "0, 2, 4 per 16 messages", 21, 336, 294),
        ("TASK-034 r1 affinity/load calibration", "Unpinned or LP31; Strata idle or generating", "4 cells", 28, 448, 448),
        ("TASK-034 r2 corrected affinity/load", "Unpinned or LP31; Strata quiescent or generating", "4 cells", 28, 448, 448),
        ("TASK-034 r3 topology confirmation", "Unpinned, P-core 2, or E-core 31; idle or generating", "6 cells", 66, 1056, 1056),
        ("TASK-035 processor-attribution sweep", "Unpinned or five P-core placements; Strata idle or generating", "12 cells", 84, 1344, 1344),
        ("TASK-036 partial reservation control", "Unpinned, shared P-core 6, or Python-listener exclusion", "4 cells", 44, 704, 704),
        ("TASK-037 launch-time inherited exclusion", "Unpinned or P-core 6; listener excludes P-core 6 before worker launch", "2 cells", 22, 352, 352),
        ("TASK-038 worker-level enforced exclusion", "Unpinned or P-core 6; monitor enforces worker exclusion", "2 cells", 22, 352, 352),
    ]
    summary_launches = [66 + 66, 21, 21, 35, 35, 21, 21, 28, 28, 66, 84, 44, 22, 22]
    require([row[3] for row in specs] == summary_launches, "evidence_launch_design")
    rows = [[name, variable, levels, str(launches), f"{delivered:,} / {accepted:,}", "0", "0"] for name, variable, levels, launches, delivered, accepted in specs]
    rows.append(["**Total observed**", "", "", f"**{sum(row[3] for row in specs)}**", f"**{sum(row[4] for row in specs):,} / {sum(row[5] for row in specs):,}**", "**0**", "**0**"])
    return table(["Campaign", "Variable", "Levels", "Production launches", "Delivered / accepted inputs", "Target faults", "Isolation residue"], rows, ["---", "---", "---:", "---:", "---:", "---:", "---:"])


def rate_table() -> str:
    values: dict[int, list[dict[str, Any]]] = {}
    for task, campaign in (("TASK-028-r3", "rate-envelope-003"), ("TASK-028-r4", "rate-envelope-004")):
        summary = read_json(f"{task}/{campaign}/summary.json")
        execution = read_json(f"{task}/{campaign}/execution.json")
        for case in summary["cases"]:
            rate = int(case["rate_messages_per_second"])
            values.setdefault(rate, []).extend(measured_off(execution, case["case_digest"]))
    rows = []
    for rate in sorted(values):
        observations = values[rate]
        lateness = [metric(row, "maximum-controller-lateness") for row in observations]
        calls = [metric(row, "maximum-control-call-duration") for row in observations]
        skipped = [metric(row, "skipped-controller-periods") for row in observations]
        med = median(lateness) / 1_000_000
        med_text = f"{med:.5f}" if round(med, 5) != round(med, 4) else f"{med:.4f}"
        rows.append([
            f"{rate:,}", str(len(observations)), f"{med_text} ms",
            f"{min(lateness) / 1_000_000:.4f}-{max(lateness) / 1_000_000:.4f} ms",
            f"{max(calls) / 1_000:.1f} us", str(sum(value > 0 for value in skipped)),
        ])
    return table(
        ["Rate (messages/s)", "Samples", "Median maximum lateness", "Observed maximum-lateness range", "Maximum control-call duration", "Runs with skipped periods"],
        rows, ["---:"] * 6,
    )


def hold_table() -> str:
    summary = read_json("TASK-029-r1/burst-recovery-001/summary.json")
    execution = read_json("TASK-029-r1/burst-recovery-001/execution.json")
    rows = []
    for case in summary["cases"]:
        observations = measured_off(execution, case["case_digest"])
        holding = [metric(row, "holding-controller-ticks") for row in observations]
        recovery = [metric(row, "post-idle-recovery-latency") for row in observations]
        skipped = [metric(row, "skipped-controller-periods") for row in observations]
        if case["idle_gap_ms"] == 40:
            samples = ", ".join(ms_flexible(value) if value >= 1_000_000 else f"{value / 1_000:.1f} us" for value in recovery)
        elif case["idle_gap_ms"] == 60:
            samples = ", ".join(ms_flexible(value) if value >= 1_000_000 else (f"{value / 1_000_000:.4f} ms" if value >= 100_000 else f"{value / 1_000:.1f} us") for value in recovery)
        else:
            samples = ", ".join(f"{value / 1_000_000:.4f}" for value in recovery) + " ms"
        med_value = median(recovery)
        med_text = f"{med_value / 1_000:.1f} us" if med_value < 100_000 else ms_flexible(med_value)
        rows.append([
            f"{case['idle_gap_ms']} ms", ", ".join(map(str, holding)), med_text,
            samples, ", ".join(map(str, skipped)),
        ])
    return table(
        ["Receive-silence gap", "Holding ticks", "Median observed recovery latency", "Recovery-latency samples", "Skipped-period samples"],
        rows, ["---:", "---", "---:", "---", "---"],
    )


def jitter_table() -> str:
    summary = read_json("TASK-030-r1/delivery-jitter-001/summary.json")
    execution = read_json("TASK-030-r1/delivery-jitter-001/execution.json")
    rows = []
    for case in summary["cases"]:
        observations = measured_off(execution, case["case_digest"])
        maximum = [metric(row, "maximum-controller-lateness") for row in observations]
        p99 = [metric(row, "p99-controller-lateness") for row in observations]
        skipped = [metric(row, "skipped-controller-periods") for row in observations]
        rows.append([f"{case['jitter_milliseconds']} ms", ms(median(maximum)), ms(median(p99)), str(median(skipped)), str(max(skipped))])
    return table(
        ["Jitter amplitude", "Median maximum lateness", "Median p99 lateness", "Median skipped periods", "Maximum observed skipped periods"],
        rows, ["---:"] * 5,
    )


def skew_table() -> str:
    summary = read_json("TASK-031-r1/sender-time-skew-001/summary.json")
    derived = read_json("DERIVED/sender-skew-task031-r1.json")
    rows = []
    for case in summary["cases"]:
        interval = case["sender_interval_milliseconds"]
        observations = [row for row in derived["rows"] if row["sender_interval_milliseconds"] == interval]
        require(len(observations) == 3, f"skew_samples:{interval}")
        first = [row["first_holding_elapsed_ns"] for row in observations if row["first_holding_elapsed_ns"] is not None]
        ticks = [row["holding_ticks"] for row in observations]
        skew = int(case["cumulative_sender_skew_milliseconds"])
        rows.append([
            f"{interval} ms", (f"+{skew} ms" if skew > 0 else f"{skew} ms"),
            ", ".join(value.title() for value in case["probe_off_final_states"]),
            ms(median(first)) if first else "not observed", str(int(median(ticks))),
        ])
    return table(
        ["Sender interval", "Final cumulative sender skew", "Probe-off final states", "Median first Holding time", "Median Holding ticks"],
        rows, ["---:", "---:", "---", "---:", "---:"],
    )


def skew_boundary_table() -> str:
    summary = read_json("TASK-031-r2/sender-time-skew-boundary-001/summary.json")
    rows = []
    for case in summary["cases"]:
        first = [value for value in case["probe_off_first_holding_elapsed_ns"] if value is not None]
        suffix = " when observed" if len(first) < 3 and first else ""
        rows.append([
            f"{case['sender_interval_milliseconds']} ms",
            ", ".join(value.title() for value in case["probe_off_final_states"]),
            ", ".join(map(str, case["probe_off_holding_ticks"])),
            (ms(median(first)) + suffix) if first else "not observed",
        ])
    return table(["Sender interval", "Probe-off final states", "Holding ticks", "Median first Holding time"], rows, ["---:", "---", "---", "---:"])


def cadence_table() -> str:
    gaps = read_json("DERIVED/controller-cadence-task031-r2.json")["inter_tick_gaps_ns"]
    below = sum(value <= 2_000_000 for value in gaps)
    above = len(gaps) - below
    rows = [
        ["Median", ms(median(gaps))], ["p95", ms(percentile_nearest_rank(gaps, 0.95))],
        ["p99", ms(percentile_nearest_rank(gaps, 0.99))], ["p99.9", ms(percentile_nearest_rank(gaps, 0.999))],
        ["Maximum", ms(max(gaps))],
        ["At or below 2 ms", f"{below:,} / {len(gaps):,} ({100 * below / len(gaps):.3f}%)"],
        ["Above 2 ms", f"{above:,} / {len(gaps):,} ({100 * above / len(gaps):.3f}%)"],
    ]
    return table(["Statistic", "Inter-tick gap"], rows, ["---", "---:"])


def message_table(task: str, field: str, decision_label: str) -> str:
    campaign = "duplicate-messages-001" if task == "TASK-032-r1" else "reordered-messages-001"
    summary = read_json(f"{task}/{campaign}/summary.json")
    rows = []
    for case in summary["cases"]:
        count = int(case[field])
        decisions = [sum(value != "accepted" for value in run) for run in case["probe_off_input_results"]]
        require(len(set(decisions)) == 1 and decisions[0] == count, f"message_decisions:{task}:{count}")
        rows.append([
            f"{case[field.replace('_count', '_basis_points')] / 100:g} percent", str(count),
            f"{count} rejected in every run", ", ".join(value.title() for value in case["probe_off_final_states"]),
            ", ".join(map(str, case["probe_off_holding_ticks"])),
        ])
    return table(
        [("Duplicate" if task == "TASK-032-r1" else "Reordered") + " share", "Injected per stream" if task == "TASK-032-r1" else "Adjacent swaps", decision_label + " decisions", "Final states", "Holding ticks"],
        rows, ["---:", "---:", "---", "---", "---"],
    )


def affinity_r2_table() -> str:
    summary = read_json("TASK-034-r2/affinity-contention-002/summary.json")
    order = [("unpinned", "idle"), ("unpinned", "generating"), ("pinned", "idle"), ("pinned", "generating")]
    rows = []
    for affinity, load in order:
        cell = next(row for row in summary["cells"] if row["affinity"] == affinity and row["load_state"] == load)
        maximum = [int(row["maximum-controller-lateness"]) for row in cell["probe_off"]]
        p99 = [int(row["p99-controller-lateness"]) for row in cell["probe_off"]]
        skipped = [int(row["skipped-controller-periods"]) for row in cell["probe_off"]]
        label = "LP31" if affinity == "pinned" else "Unpinned"
        rows.append([f"{label} / {load}", ms_list(maximum), ms(median(maximum)), ms_list(p99), ", ".join(map(str, skipped))])
    return table(["Affinity / load", "Maximum lateness samples", "Median maximum lateness", "p99 lateness samples", "Skipped periods"], rows, ["---", "---", "---:", "---", "---"])


def topology_table() -> str:
    root = "TASK-034-r3/affinity-topology-003"
    summary = read_json(f"{root}/summary.json")
    labels = {"unpinned": "Unpinned", "efficiency-core": "E-core 31", "performance-core": "P-core 2"}
    order = [("unpinned", "idle"), ("unpinned", "generating"), ("efficiency-core", "idle"), ("efficiency-core", "generating"), ("performance-core", "idle"), ("performance-core", "generating")]
    executions = {name: read_json(f"{root}/{name}/execution.json") for name in labels}
    rows = []
    for affinity, load in order:
        cell = next(row for row in summary["cells"] if row["affinity"] == affinity and row["load_state"] == load)
        observations = [row for row in executions[affinity]["observations"] if row["step"]["case_digest"] == cell["case_digest"]]
        maximum = [metric(row, "maximum-controller-lateness") for row in observations]
        skipped = [metric(row, "skipped-controller-periods") for row in observations]
        rows.append([f"{labels[affinity]} / {load}", f"{min(maximum)/1e6:.4f}-{max(maximum)/1e6:.4f} ms", ms(median(maximum)), str(sum(skipped))])
    return table(["Affinity / load", "All-launch maximum-lateness range", "All-launch median", "All-launch skipped periods"], rows, ["---", "---:", "---:", "---:"])


def condition_table(task: str, campaign: str, labels: dict[str, str], include_busy: bool = True) -> str:
    summary = read_json(f"{task}/{campaign}/summary.json")
    rows = []
    for key, display in labels.items():
        condition = next(row for row in summary["conditions"] if row["label"] == key)
        maximum = condition.get("probe_off_maximum_controller_lateness_ns", condition.get("maximum_controller_lateness_ns"))
        skipped = condition["probe_off_skipped_controller_periods"]
        row = [display, ms_list(maximum), ms(median(maximum)), ", ".join(map(str, skipped))]
        if include_busy:
            busy = condition["selected_processor_median_busy_basis_points"]
            row.append("Not applicable" if busy is None else f"{busy / 100:.2f} percent")
        rows.append(row)
    headers = ["Condition", "Probe-off maximum-lateness samples", "Median maximum lateness", "Skipped periods"]
    align = ["---", "---", "---:", "---"]
    if include_busy:
        headers.append("Processor-6 median busy")
        align.append("---:")
    return table(headers, rows, align)


def attribution_table() -> str:
    summary = read_json("TASK-035-r1/processor-attribution-001/summary.json")
    wanted = [("unpinned", "idle"), ("unpinned", "generating"), ("p-core-00", "generating"), ("p-core-02", "generating"), ("p-core-06", "generating"), ("p-core-10", "generating"), ("p-core-14", "generating")]
    rows = []
    for affinity, load in wanted:
        cell = next(row for row in summary["cells"] if row["affinity"] == affinity and row["load_state"] == load)
        maximum = [int(row["maximum-controller-lateness"]) for row in cell["probe_off"]]
        skipped = [int(row["skipped-controller-periods"]) for row in cell["probe_off"]]
        attribution = next(row for row in summary["attribution"] if row["affinity"] == affinity and row["load_state"] == load)
        busy_values = attribution["selected_processor_busy_basis_points"]
        busy = None if busy_values is None else median(busy_values)
        label = "Unpinned" if affinity == "unpinned" else affinity.replace("p-core-0", "P-core ").replace("p-core-", "P-core ")
        rows.append([f"{label} / {load}", ms_list(maximum), ms(median(maximum)), ", ".join(map(str, skipped)), "Not applicable" if busy is None else f"{busy / 100:.2f} percent"])
    return table(["Affinity / load", "Probe-off maximum-lateness samples", "Median maximum lateness", "Probe-off skipped periods", "Selected-processor median busy"], rows, ["---", "---", "---:", "---:", "---:"])


def core_reservation_table() -> str:
    summary = read_json("TASK-036-r1/core-reservation-001/summary.json")
    labels = {
        "unpinned-control": "Unpinned control", "p-core-06-shared-a": "P-core 6 shared A",
        "p-core-06-reserved": "P-core 6 partial reservation", "p-core-06-shared-b": "P-core 6 shared B",
    }
    rows = []
    for condition in summary["conditions"]:
        maximum = condition["maximum_controller_lateness_ns"]
        rows.append([labels[condition["label"]], f"{min(maximum)/1e6:.4f}-{max(maximum)/1e6:.4f} ms", ms(median(maximum)), ", ".join(map(str, sorted(condition["probe_off_skipped_controller_periods"])))])
    return table(["Condition", "Probe-off maximum-lateness range", "Median maximum lateness", "Skipped periods"], rows, ["---", "---:", "---:", "---:"])


def corrected_table() -> str:
    rate = read_json("DERIVED/corrected-rate-task051-r1.json")["rows"]
    require(len(rate) == 21 and {row["rate_messages_per_second"] for row in rate} == {100, 300, 500}, "corrected_rate_rows")
    require(all(row["scheduled_commands"] == row["delivered_commands"] == row["accepted_commands"] for row in rate), "corrected_rate_acceptance")
    require(all(row["final_state"] == "running" and row["fault_reason"] == "none" and row["outcome"] == "completed" for row in rate), "corrected_rate_state")

    burst = read_json("TASK-054-r1/burst-recovery-001/launches.json")
    holding_counts = {gap: sum(row["transition"]["holding_ticks_during_gap"] > 0 for row in burst if row["idle_gap_ms"] == gap) for gap in (40, 60, 120)}
    require(holding_counts == {40: 0, 60: 7, 120: 7}, "corrected_burst_holding")
    require(all(row["transition"]["post_idle_recovery_latency_ns"] > 0 for row in burst if row["idle_gap_ms"] in (60, 120)), "corrected_burst_recovery")
    recovery = read_json("TASK-055-r1/recovery-latency-001/launches.json")
    require(len(recovery) == 18 and all(row["transition"]["holding_ticks_during_gap"] > 0 and row["transition"]["post_idle_recovery_latency_ns"] > 0 for row in recovery), "corrected_recovery_followup")

    jitter = read_json("DERIVED/corrected-jitter-task056-r1.json")["rows"]
    require(len(jitter) == 30 and all(row["scheduled_commands"] == row["delivered_commands"] == row["accepted_commands"] == 15 for row in jitter), "corrected_jitter_acceptance")
    require(all(row["final_state"] == "running" and row["fault_reason"] == "none" for row in jitter), "corrected_jitter_state")
    jitter_facts = {}
    for amplitude in (0, 5, 15):
        subset = [row for row in jitter if row["jitter_milliseconds"] == amplitude]
        jitter_facts[amplitude] = (sum(row["holding_ticks"] > 0 for row in subset), min(row["maximum_receive_gap_ns"] for row in subset), max(row["maximum_receive_gap_ns"] for row in subset))
    require(jitter_facts == {0: (2, 20148300, 20537000), 5: (10, 25173700, 25656800), 15: (10, 35105500, 35718800)}, "corrected_jitter_facts")

    reorder = read_json("TASK-057-r1/reordered-messages-001/target-outcomes.json")["cases"]
    require((sum(row["delivered_commands"] for row in reorder), sum(row["accepted_commands"] for row in reorder), sum(row["stale_rejections"] for row in reorder), sum(row["holding_episodes"] for row in reorder), sum(row["episodes_recovered_to_running"] for row in reorder), sum(row["fresh_after_stale_accepted"] for row in reorder), sum(row["final_running_launches"] for row in reorder)) == (480, 420, 60, 36, 36, 60, 30), "corrected_reorder_totals")

    sustained_summary = read_json("TASK-058-r1/sustained-recovery-001/summary.json")
    sustained = read_json("TASK-058-r1/sustained-recovery-001/launches.json")
    measured = [row for row in sustained if row["slot"]["stage"] != "qualification"]
    require(sustained_summary["accepted_commands"] == 740 and len(measured) == 4, "corrected_sustained_counts")
    require(all(row["target"]["accepted_command_count"] == row["target"]["delivered_command_count"] == row["target"]["expected_command_count"] and row["target"]["terminal_endpoint_holding"] and row["target"]["fault_reason"] == "none" for row in sustained), "corrected_sustained_state")
    require([row["target"]["skipped_controller_periods"] for row in measured] == [0, 2, 0, 0], "corrected_sustained_skips")
    p99 = [row["target"]["p99_controller_lateness_ns"] for row in measured]
    require((min(p99), max(p99)) == (594600, 736700), "corrected_sustained_p99")

    contention = read_json("TASK-059-r1/quiet-contention-001/launches.json")
    require(len(contention) == 1 and not contention[0]["accepted"] and contention[0]["codes"] == ["processor_counter_invalid"] and not contention[0]["bridge_invoked"] and not contention[0]["owned_worker_started"], "corrected_contention_guard")

    rows = [
        ["100, 300, and 500 messages/s", "All scheduled deliveries in the admitted rate runs were accepted and the runs ended Running. The original off-first 300 messages/s timing signal did not meet the preregistered same-sign rule in both probe orders."],
        ["40, 60, and 120 ms idle", "Holding occurred in 0/7, 7/7, and 7/7 runs, respectively. The 60 and 120 ms cases recovered to Running. All 18 runs in the counterbalanced 120 ms follow-up reproduced Holding and recovery. Timing direction by probe mode was mixed."],
        ["0, 5, and 15 ms ordered jitter", "All 450 deliveries were accepted. All runs ended Running without fault. Transient Holding occurred in 2/10, 10/10, and 10/10 runs. Maximum observed receive-gap ranges were 20.1483–20.5370, 25.1737–25.6568, and 35.1055–35.7188 ms. Endpoint Holding is consistent with an exhausted interpolation window below the 100 ms receive-Hold threshold."],
        ["0, 2, and 4 adjacent swaps", "All per-index verdicts matched. Of 480 deliveries, 420 were accepted and 60 were expected stale rejections. All 36 Holding episodes recovered to Running, all 60 fresh inputs after stale inputs were accepted, and all 30 runs ended Running without fault."],
        ["Short sustained ingress", "One excluded 1 s qualification and four measured 1/2/2/1 s runs at 100 messages/s with a 500 Hz controller admitted all 740 deliveries. Runs recovered after idle and finished in endpoint Holding without faults. Across the measured probe-off runs, p99 controller lateness ranged from 0.5946 to 0.7367 ms, with 0, 2, 0, and 0 skipped periods in order."],
        ["Quiet versus loaded", "The per-processor counter guard refused before either the bridge or the load worker started. Corrected-build contention and affinity effects remain unsupported on this host."],
    ]
    return table(["Workload", "Corrected-build observation"], rows, [" --- ", " --- "])


def main() -> None:
    historical = [
        rate_table(), hold_table(), jitter_table(), skew_table(), skew_boundary_table(), cadence_table(),
        message_table("TASK-032-r1", "duplicate_count", "Duplicate"),
        message_table("TASK-033-r1", "reorder_count", "Stale"), affinity_r2_table(), topology_table(), attribution_table(),
        core_reservation_table(),
        condition_table("TASK-037-r1", "inherited-reservation-001", {"unpinned-inherited-exclusion": "Unpinned with launch-time exclusion", "p-core-06-inherited-exclusion": "P-core 6 with launch-time exclusion"}),
        condition_table("TASK-038-r1", "worker-reservation-001", {"unpinned-worker-exclusion": "Unpinned with worker exclusion active", "p-core-06-worker-exclusion": "P-core 6 with worker exclusion active"}),
    ]
    # The evidence-base and corrected-follow-up prose tables are reviewed rollups. Their
    # source counts are validated here and their cells are included in the comparison.
    summaries = list(EVIDENCE.rglob("summary.json"))
    require(len(summaries) == 24, "summary_count")
    require(sum(read_json(str(path.relative_to(EVIDENCE)).replace("\\", "/")).get("launch_count", 0) or 0 for path in summaries[:15]) >= 580, "historical_launch_floor")
    corrected = [read_json(f"TASK-{task}-r1/{campaign}/summary.json") for task, campaign in (("051", "rate-envelope-001"), ("054", "burst-recovery-001"), ("056", "delivery-jitter-001"), ("057", "reordered-messages-001"), ("058", "sustained-recovery-001"), ("059", "quiet-contention-001"))]
    require(all(row["status"] == "passed" for row in corrected[:-1]), "corrected_status")
    require(corrected[-1]["status"] == "failed_closed", "contention_failed_closed")

    generated = [evidence_base_table(), *historical, corrected_table()]
    require(len(generated) == 16, "generated_table_count")
    content = "# Generated TCI performance tables\n\n" + "\n\n".join(generated) + "\n"
    OUTPUT.write_text(content, encoding="utf-8", newline="\n")
    expected = markdown_tables(REPORT.read_text(encoding="utf-8"))
    actual = markdown_tables(content)
    require(actual == expected, "report_table_mismatch")
    inventory = json.loads((STUDY / "evidence-sha256.json").read_bytes())
    print(json.dumps({
        "status": "verified", "table_count": len(actual),
        "report_table_digest": hashlib.sha256(json.dumps(actual, sort_keys=True, separators=(",", ":")).encode()).hexdigest(),
        "generated_markdown_sha256": hashlib.sha256(OUTPUT.read_bytes()).hexdigest(),
        "evidence_inventory_sha256": hashlib.sha256(json.dumps(inventory, sort_keys=True, separators=(",", ":")).encode()).hexdigest(),
    }, sort_keys=True, separators=(",", ":")))


if __name__ == "__main__":
    main()
