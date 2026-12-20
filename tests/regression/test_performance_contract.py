from __future__ import annotations

import ast
from pathlib import Path

MODULE = Path("src/adversarial_testing/tci/performance.py")


def test_performance_contract_has_no_execution_model_or_mutation_imports() -> None:
    tree = ast.parse(MODULE.read_text("utf-8"))
    imported = {
        alias.name
        for node in ast.walk(tree)
        if isinstance(node, (ast.Import, ast.ImportFrom))
        for alias in node.names
    }
    forbidden = {"subprocess", "socket", "requests", "httpx", "dspy", "langgraph"}
    assert imported.isdisjoint(forbidden)
    assert not any(name.startswith("adversarial_testing.adapters") for name in imported)
    assert not any(name.startswith("adversarial_testing.model") for name in imported)
    assert not any(name.startswith("adversarial_testing.evidence") for name in imported)


def test_performance_contract_exposes_no_execution_or_acceptance_verbs() -> None:
    tree = ast.parse(MODULE.read_text("utf-8"))
    names = {
        node.name
        for node in ast.walk(tree)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    }
    prohibited = {
        "run",
        "execute",
        "launch",
        "invoke",
        "apply_patch",
        "accept_finding",
        "integrate",
        "retain",
    }
    assert names.isdisjoint(prohibited)


def test_contract_documents_preserve_measurement_and_authority_boundaries() -> None:
    contract = Path("docs/contracts/tci-performance-envelope-v1.md").read_text("utf-8").lower()
    operations = Path("docs/operations/TCI_PERFORMANCE_ENVELOPE.md").read_text("utf-8").lower()
    for phrase in (
        "observed envelope",
        "explicit contract",
        "probe-off",
        "probe-on",
        "source inspection",
        "advisory",
    ):
        assert phrase in contract
    for phrase in ("does not execute", "no network", "human", "immutable"):
        assert phrase in operations
