"""Independent authority and replay regressions for performance execution."""

from __future__ import annotations

import ast
import importlib.util
import inspect
import json
from dataclasses import replace
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

from adversarial_testing.tci import performance_execution as execution

ROOT = Path(__file__).resolve().parents[2]


def _focused_module() -> object:
    path = ROOT / "tests" / "tci" / "test_performance_execution.py"
    spec = importlib.util.spec_from_file_location("_performance_execution_fixtures", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_public_boundary_has_no_ambient_execution_authority() -> None:
    tree = ast.parse(inspect.getsource(execution))
    forbidden_imports = {
        "asyncio",
        "docker",
        "httpx",
        "os",
        "pathlib",
        "requests",
        "socket",
        "subprocess",
    }
    imported = {
        alias.name.split(".", 1)[0]
        for node in ast.walk(tree)
        if isinstance(node, (ast.Import, ast.ImportFrom))
        for alias in node.names
    }
    assert imported.isdisjoint(forbidden_imports)
    for name in (
        "executable",
        "network",
        "provider",
        "model",
        "cache",
        "oracle",
        "accept",
        "patch",
        "publish",
        "robot",
        "ros2",
    ):
        assert name not in execution.__all__


def test_schema_is_closed_self_contained_and_bounded() -> None:
    path = ROOT / "schemas" / "tci" / "performance-execution.schema.json"
    schema = json.loads(path.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    text = json.dumps(schema, sort_keys=True)
    assert schema["$schema"] == "https://json-schema.org/draft/2020-12/schema"
    assert "additionalProperties" in text
    assert "maxItems" in text
    assert "../" not in text and "file://" not in text


def test_replay_is_byte_stable_and_mutations_fail_closed() -> None:
    fixtures = _focused_module()
    first = fixtures.execute_record()
    second = fixtures.execute_record()
    assert first.to_canonical() == second.to_canonical()
    assert first.digest == second.digest

    unknown = first.to_canonical()
    unknown["unknown"] = "not admitted"
    with pytest.raises(execution.PerformanceExecutionError):
        execution.PerformanceExecutionRecord.from_mapping(unknown)

    duplicate = first.to_canonical()
    duplicate["observations"][1] = duplicate["observations"][0]
    with pytest.raises(execution.PerformanceExecutionError):
        execution.PerformanceExecutionRecord.from_mapping(duplicate)

    mixed_plan = first.to_canonical()
    mixed_plan["calibrations"][0]["pair"]["plan_digest"] = "9" * 64
    with pytest.raises(execution.PerformanceExecutionError):
        execution.PerformanceExecutionRecord.from_mapping(mixed_plan)


def test_mismatched_result_is_retained_as_refusal_not_measurement() -> None:
    fixtures = _focused_module()
    admitted = fixtures.one_case_matrix()
    foreign_document = json.loads(
        fixtures.requests(fixtures.CASE_TWO, "foreign")[0].canonical
    )

    def executor(request: object, *, probe_mode: execution.ProbeMode) -> object:
        result = fixtures.result_for(request)
        if probe_mode is execution.ProbeMode.ON:
            return replace(result, request=foreign_document)
        return result

    record = execution.run_probe_calibration(
        fixtures.plan(),
        (fixtures.CASE_ONE,),
        admitted,
        fixtures.configuration(),
        executor=executor,
        metric_extractor=lambda _: {"control-latency": 50_000},
    )
    refused = [item for item in record.measured_observations if not item.observed]
    assert refused
    assert all(item.metrics == () for item in refused)
    assert record.calibrations[0].calibration.reason == "missing_samples"


def test_each_case_is_served_only_its_own_distinct_requests() -> None:
    fixtures = _focused_module()
    admitted = fixtures.two_case_matrix()
    seen: list[tuple[str, str]] = []

    def executor(
        request: object, *, probe_mode: execution.ProbeMode
    ) -> object:
        seen.append((request.data["scenario"]["scenario_id"], request.digest))
        return fixtures.result_for(request)

    record = execution.run_probe_calibration(
        fixtures.plan(max_cases=2),
        (fixtures.CASE_ONE, fixtures.CASE_TWO),
        admitted,
        fixtures.configuration(),
        executor=executor,
        metric_extractor=lambda _: {"control-latency": 50_000},
    )

    expected = [
        (
            observation.step.case_digest,
            admitted.request_for(
                observation.step.case_digest,
                observation.step.repetition or 1,
            ).digest,
        )
        for observation in record.observations
    ]
    assert seen == expected
    assert admitted.bindings[0].scenario_digest != admitted.bindings[1].scenario_digest
    assert set(admitted.bindings[0].request_digests).isdisjoint(
        admitted.bindings[1].request_digests
    )


def test_package_exports_the_closed_execution_surface() -> None:
    from adversarial_testing import tci

    assert tci.PerformanceExecutionRecord is execution.PerformanceExecutionRecord
    assert tci.run_probe_calibration is execution.run_probe_calibration
    assert tci.build_execution_schedule is execution.build_execution_schedule
