"""Independent regression boundary for the TASK-025 production real-thread host adapter.

This suite is deliberately separate from the focused adapter suite so that a change there cannot
silently relax the boundary: the adapter may drive the one integrated Windows isolation sequence and
nothing else. No execution, evidence write, oracle, patch, acceptance, campaign, or integration
capability may enter the adapter, the package surface that re-exports it, or the operations document
that describes it.
"""

from __future__ import annotations

import ast
import inspect
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[2]
ADAPTER_DIR = ROOT / "src" / "adversarial_testing" / "adapters" / "tci"
MODULE = ADAPTER_DIR / "real_time_process.py"
PACKAGE_INIT = ADAPTER_DIR / "__init__.py"
CONTRACT_MODULE = ADAPTER_DIR / "real_time.py"
WINDOWS_MODULE = ADAPTER_DIR / "windows.py"
RESULT_SCHEMA = ROOT / "schemas" / "tci" / "real-time-result.schema.json"
OPERATIONS_DOC = ROOT / "docs" / "operations" / "TCI_REAL_TIME_M3.md"

FORBIDDEN_IMPORT_ROOTS = frozenset(
    {
        "asyncio",
        "ctypes",
        "http",
        "httpx",
        "multiprocessing",
        "os",
        "requests",
        "shutil",
        "signal",
        "socket",
        "sqlite3",
        "subprocess",
        "tempfile",
        "threading",
        "urllib",
    }
)
FORBIDDEN_PACKAGE_ROOTS = (
    "adversarial_testing.campaign",
    "adversarial_testing.evidence",
    "adversarial_testing.model",
    "adversarial_testing.optimization",
    "adversarial_testing.orchestration",
    "adversarial_testing.tci.performance",
)
FORBIDDEN_SURFACE_MARKERS = (
    "campaign",
    "sink",
    "oracle",
    "model",
    "provider",
    "cache",
    "patch",
    "accept",
    "integration",
    "network",
    "ros",
    "robot",
    "hardware",
    "retry",
    "fallback",
    "discover",
    "search",
    "which",
    "classify",
    "verdict",
    "publish",
    "finding",
    "performance",
)
ALLOWED_STDLIB_ROOTS = frozenset(
    {"__future__", "collections", "dataclasses", "hashlib", "pathlib", "typing"}
)
#: Tokens that may not appear anywhere in the adapter, in code or in prose. Each is a launch,
#: ambient-state, or unbounded-lifetime primitive the adapter must inherit from the host layer instead.
FORBIDDEN_TOKENS = (
    "os.environ",
    "os.getenv",
    "getenv",
    "shutil",
    "which(",
    "subprocess",
    "Popen",
    "socket",
    "urllib",
    "http.client",
    "requests",
    "glob(",
    "os.system",
    "threading",
    "tempfile",
    "time.sleep",
    "for attempt in",
    "while True",
    "open(",
    "mkdir",
    "unlink",
    "rmtree",
    "CreateProcess",
    "shell=",
    "cmd.exe",
    "LoadLibrary",
    "connect(",
)
#: Tokens that would mean a child measurement was read as anything other than opaque data.
INTERPRETATION_TOKENS = (
    "statistics",
    "mean(",
    "median",
    "percentile",
    "threshold",
    "severity",
    "calibrat",
    "lateness",
    "verdict",
    "classify",
    "score",
    "normali",
)


def _imported_names(path: Path) -> set[str]:
    tree = ast.parse(path.read_text("utf-8"))
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0:
            names.add(node.module or "")
    return names


def _module_level_names(path: Path) -> set[str]:
    tree = ast.parse(path.read_text("utf-8"))
    names: set[str] = set()
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.add(node.name)
        elif isinstance(node, ast.Assign):
            names.update(target.id for target in node.targets if isinstance(target, ast.Name))
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            names.add(node.target.id)
    return names


def _package_exports() -> set[str]:
    tree = ast.parse(PACKAGE_INIT.read_text("utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
            isinstance(target, ast.Name) and target.id == "__all__" for target in node.targets
        ):
            value = node.value
            assert isinstance(value, (ast.List, ast.Tuple)), "package __all__ is not a literal"
            return {
                element.value
                for element in value.elts
                if isinstance(element, ast.Constant) and isinstance(element.value, str)
            }
    raise AssertionError("package __all__ not found")


def _public_surface() -> set[str]:
    from adversarial_testing.adapters.tci import real_time_process as adapter

    return (
        set(adapter.__all__)
        | set(dir(adapter.RealTimeProcessRunner))
        | set(dir(adapter.RealTimeHostConfiguration))
        | set(dir(adapter.RealTimeProcessOutcome))
    )


def test_adapter_imports_stay_inside_the_boundary() -> None:
    imported = _imported_names(MODULE)
    assert imported.isdisjoint(FORBIDDEN_IMPORT_ROOTS), imported & FORBIDDEN_IMPORT_ROOTS
    for root in FORBIDDEN_PACKAGE_ROOTS:
        assert not {name for name in imported if name.startswith(root)}, root
    assert not any(name.startswith("adversarial_testing.adapters") for name in imported)
    roots = {name.split(".")[0] for name in imported}
    assert roots <= ALLOWED_STDLIB_ROOTS, roots - ALLOWED_STDLIB_ROOTS


def test_adapter_reads_no_ambient_state_and_launches_nothing_itself() -> None:
    source = MODULE.read_text("utf-8")
    for forbidden in FORBIDDEN_TOKENS:
        assert forbidden not in source, forbidden


def test_adapter_never_interprets_a_child_measurement() -> None:
    source = MODULE.read_text("utf-8").lower()
    for forbidden in INTERPRETATION_TOKENS:
        assert forbidden not in source, forbidden


def test_adapter_reuses_the_one_integrated_isolation_sequence() -> None:
    source = MODULE.read_text("utf-8")
    boundary_source = WINDOWS_MODULE.read_text("utf-8")
    assert "WindowsIsolationBoundary" in source
    for policy in (
        "create_zero_capability_appcontainer",
        "assign_constrained_job",
        "verify_constrained_job",
        "has_loopback_exemption",
        "create_empty_sandbox",
        "terminate_process_tree",
        "cleanup",
    ):
        assert policy in source, policy
        assert policy in boundary_source, policy
    assert "shell=" not in source
    assert "cmd.exe" not in source.lower()


def test_adapter_public_surface_carries_no_authority() -> None:
    for name in sorted(_public_surface()):
        lowered = name.lower()
        for marker in FORBIDDEN_SURFACE_MARKERS:
            assert marker not in lowered, f"{name}:{marker}"


def test_package_exports_widen_only_with_the_host_adapter_surface() -> None:
    exported = _package_exports()
    added = {
        name
        for name in exported
        if "RealTimeProcess" in name or name.startswith("REAL_TIME_DISPOSITIONS")
    }
    assert added == {
        "REAL_TIME_DISPOSITIONS",
        "RealTimeProcessOutcome",
        "RealTimeProcessRunner",
    }
    for name in added:
        assert name in exported, name
    for marker in FORBIDDEN_SURFACE_MARKERS:
        assert not any(marker in name.lower() for name in added), marker
    assert exported >= {"WindowsIsolationBoundary", "RealTimeRequest", "RealTimeResult"}


def test_adapter_exposes_exactly_one_entry_point() -> None:
    from adversarial_testing.adapters.tci import real_time_process as adapter

    public = {
        name
        for name, member in inspect.getmembers(adapter.RealTimeProcessRunner, inspect.isfunction)
        if not name.startswith("_")
    }
    assert public == {"serve_once"}
    assert not hasattr(adapter.RealTimeProcessRunner, "operations")
    assert not hasattr(adapter.RealTimeProcessRunner, "configuration")


def test_dispositions_and_terminations_match_the_frozen_schema() -> None:
    from adversarial_testing.adapters.tci import real_time_process as adapter

    schema_text = RESULT_SCHEMA.read_text("utf-8")
    assert set(adapter.DISPOSITIONS) == {
        "exited",
        "request_rejected",
        "launch_failed",
        "timed_out",
        "cancelled",
        "output_limit_exceeded",
        "adapter_failure",
    }
    for value in (*adapter.DISPOSITIONS, *adapter.TERMINATIONS):
        assert f'"{value}"' in schema_text, value


def test_diagnostics_are_a_closed_vocabulary() -> None:
    from adversarial_testing.adapters.tci import real_time_process as adapter

    assert len(adapter.DISPOSITION_CODES) <= adapter.MAX_DIAGNOSTIC_CODES
    assert adapter.DISPOSITION_CODES.isdisjoint(
        {"retry", "fallback", "discover", "verdict", "accept", "finding", "classify"}
    )


@pytest.mark.parametrize(
    "code",
    [
        "retry",
        "fallback",
        "discover",
        "verdict",
        "accept",
        "finding",
        "classify",
        "child_run_members_invalid",
        "child_not_object",
        "child_sections_invalid",
    ],
)
def test_open_or_interpreting_diagnostic_codes_are_unreachable(code: str) -> None:
    from adversarial_testing.adapters.tci import real_time_process as adapter

    assert code not in adapter.DISPOSITION_CODES
    assert adapter._diagnostics((code,)) == {"codes": [], "truncated": False}


def test_operations_document_records_the_production_boundary() -> None:
    operations = OPERATIONS_DOC.read_text("utf-8").lower()
    for phrase in (
        "real_time_process",
        "appcontainer",
        "job object",
        "kill-on-close",
        "never retry",
        "cleanup",
        "does not compile",
        "not authorization",
        "later acceptance activity",
    ):
        assert phrase in operations, phrase


def test_frozen_contract_surface_is_not_widened_by_the_adapter() -> None:
    from adversarial_testing.adapters.tci import real_time

    contract_names = _module_level_names(CONTRACT_MODULE)
    assert "build_result_envelope" not in contract_names
    assert "serve_once" not in contract_names
    assert real_time.CHILD_CONTRACT_VERSION == "tci-rt-child/1"


def test_adapter_module_level_names_avoid_execution_verbs() -> None:
    names = _module_level_names(MODULE)
    for name in sorted(names):
        assert not name.lower().startswith(
            ("execute", "apply", "accept", "retain", "run", "publish", "retry", "discover")
        ), name
    assert "main" not in names


def test_adapter_is_not_wired_into_any_orchestration_surface() -> None:
    consumers = sorted(
        path.relative_to(ROOT).as_posix()
        for path in ROOT.glob("src/**/*.py")
        if path is not MODULE and "real_time_process" in path.read_text("utf-8")
    )
    assert consumers == ["src/adversarial_testing/adapters/tci/__init__.py"]


def test_no_live_host_state_is_reachable_from_the_configuration() -> None:
    from adversarial_testing.adapters.tci import real_time_process as adapter

    config_members = {name.lower() for name in dir(adapter.RealTimeHostConfiguration)}
    assert not config_members & {"cwd", "working_directory", "path", "env", "environ"}
    with pytest.raises(adapter.RealTimeHostError):
        adapter.RealTimeHostConfiguration(
            executable=Any,  # type: ignore[arg-type]
            operations=object(),  # type: ignore[arg-type]
        )
