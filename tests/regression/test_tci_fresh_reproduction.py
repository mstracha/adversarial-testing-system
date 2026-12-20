"""Fail-closed checks for the public fresh virtual-time entry point."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from adversarial_testing.adapters.tci.contract import CANDIDATE_SCHEMAS, result_schema_validator
from adversarial_testing.adapters.tci.windows_native import HostJob, WindowsHostOperations
from tools import reproduce_tci_virtual_time as fresh
from tools import verify_fresh_tci_virtual_time as offline


def test_build_requires_matching_compiler_and_executable(tmp_path: Path) -> None:
    build = tmp_path / "build"
    tci = tmp_path / "tci"
    tci.mkdir()
    compiler = build / "CMakeFiles/4/CMakeCXXCompiler.cmake"
    compiler.parent.mkdir(parents=True)
    compiler.write_text(f'set(CMAKE_CXX_COMPILER_VERSION "{fresh.COMPILER}")', encoding="utf-8")
    (build / "CMakeCache.txt").write_text(
        f"TARGET_PROFILE:STRING={fresh.PROFILE}\n"
        f"TCI_SOURCE_COMMIT:STRING={fresh.COMMIT}\n"
        f"TCI_SOURCE_DIR:PATH={tci.as_posix()}\n"
        f"CMAKE_HOME_DIRECTORY:PATH={fresh.ROOT.as_posix()}/native/tci_virtual_time_bridge\n"
        "CMAKE_BUILD_TYPE:STRING=Release\nCMAKE_GENERATOR:INTERNAL=NMake Makefiles\n"
        "BUILD_TESTING:BOOL=OFF\n",
        encoding="utf-8",
    )
    for path in (
        build / f"CMakeFiles/{fresh.BRIDGE}.dir/flags.make",
        build / "tci/CMakeFiles/teleoperation_command_interpolator.dir/flags.make",
    ):
        path.parent.mkdir(parents=True)
        path.write_text("CXX_FLAGS = /O2 /Z7 -MT\n", encoding="utf-8")
    executable = build / f"{fresh.BRIDGE}.exe"
    executable.write_bytes(b"test fixture")
    digest = fresh.sha256(executable.read_bytes())
    assert fresh.verify_build(build, tci, digest)[0] == executable
    with pytest.raises(ValueError, match="bridge_byte_identity"):
        fresh.verify_build(build, tci, "0" * 64)
    compiler.write_text('set(CMAKE_CXX_COMPILER_VERSION "19.44.35222.0")', encoding="utf-8")
    with pytest.raises(ValueError, match="build_compiler"):
        fresh.verify_build(build, tci, digest)


def test_child_requires_catalog_verdict_and_complete_capture() -> None:
    scenarios, _ = fresh.prepare_inputs()
    case = next(record for record in scenarios if record["scenario_id"] == "tci-normal-completion")
    proof = (
        fresh.ROOT
        / "studies/tci/virtual-time-r5/evidence/production-campaign-003"
        / "children/tci-normal-completion/repeat-01.json"
    ).read_bytes()
    validator = result_schema_validator(CANDIDATE_SCHEMAS)
    sections = {
        name: validator.evolve(
            schema={
                "$defs": validator.schema["$defs"],
                "$ref": f"#/$defs/{name}",
            }
        )
        for name in ("run", "evidence")
    }
    fresh.check_child(proof, case["expectation"], sections)
    with pytest.raises(ValueError, match="mechanical_expectation"):
        fresh.check_child(proof, {**case["expectation"], "final_state": "fault"}, sections)
    changed = json.loads(proof)
    changed["evidence"]["capture"]["input_complete"] = False
    with pytest.raises(ValueError, match="capture_incomplete"):
        fresh.check_child(fresh.canonical_bytes(changed), case["expectation"], sections)


@pytest.mark.parametrize(("state", "admitted"), [("signaled", True), ("timeout", False)])
def test_exit_must_be_observed_after_job_release(
    monkeypatch: pytest.MonkeyPatch, state: str, admitted: bool
) -> None:
    calls = []
    operations = object.__new__(fresh.FreshHostOperations)

    def close(handle: int) -> bool:
        calls.append(("close", handle))
        return True

    def wait(handle: int, timeout: int) -> str:
        calls.append(("wait", handle))
        return state

    def cleanup(self: Any, process: Any, job: Any, *_: Any) -> bool:
        calls.append(("cleanup", job))
        return True

    operations.api = SimpleNamespace(close_handle=close, wait=wait)
    monkeypatch.setattr(WindowsHostOperations, "cleanup", cleanup)
    process = SimpleNamespace(started=SimpleNamespace(process_handle=5))
    assert operations.cleanup(process, HostJob(42, process), None, None, "test") is admitted
    assert calls == [("close", 42), ("wait", 5), ("cleanup", None)]


@pytest.fixture
def sealed_run(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> tuple[argparse.Namespace, Path]:
    revision, bridge = "1" * 40, "2" * 64
    runner = fresh.sha256(b"approved runner version")
    monkeypatch.setattr(offline, "runner_digest", lambda _: runner)
    plan = fresh.plan_record(
        "4" * 32, revision, runner, bridge, dict.fromkeys(fresh.BUILD_BINDINGS, "5" * 64)
    )
    root = tmp_path / "evidence"
    capture = root / "launches"
    capture.mkdir(parents=True)
    plan_sha = fresh.write_new(root / "plan.json", fresh.canonical_bytes(plan))
    cases, template = fresh.prepare_inputs()
    history = fresh.ROOT / "studies/tci/virtual-time-r5/evidence/production-campaign-003/children"
    rows = []
    for index, case in enumerate(cases, 1):
        scenario = case["scenario_id"]
        for repetition in range(1, fresh.REPETITIONS + 1):
            slot = f"{index:02d}-{repetition:02d}"
            request = fresh.expected_request(template, case, plan, slot)
            (capture / f"{slot}.request.json").write_bytes(request.canonical)
            child = (history / scenario / f"repeat-{repetition:02d}.json").read_bytes()
            child_sha = fresh.write_new(capture / f"{slot}.child.json", child)
            armed_sha = fresh.write_new(
                capture / f"{slot}.armed.json",
                fresh.canonical_bytes(
                    fresh.started_slot(plan_sha, slot, scenario, repetition, request.digest)
                ),
            )
            admitted_sha = fresh.write_new(
                capture / f"{slot}.admitted.json",
                fresh.canonical_bytes(fresh.admitted_slot(armed_sha, child_sha)),
            )
            rows.append(
                {
                    "slot": slot,
                    "request_sha256": request.digest,
                    "child_sha256": child_sha,
                    "armed_sha256": armed_sha,
                    "admitted_sha256": admitted_sha,
                }
            )
    receipt = fresh.write_new(
        root / "receipt.json", fresh.canonical_bytes(fresh.success_receipt(plan_sha, rows))
    )
    return argparse.Namespace(
        evidence=root,
        ats_commit=revision,
        bridge_sha256=bridge,
        receipt_sha256=receipt,
        exported_runner_sha256=None,
    ), capture


def test_sealed_run_replays_and_binds_attributed_revision(
    sealed_run: tuple[argparse.Namespace, Path],
) -> None:
    args, _ = sealed_run
    first = offline.verify(args)
    assert first == offline.verify(args)
    assert first["admitted_launches"] == 33 and first["deterministic_scenarios"] == 11
    args.ats_commit = "f" * 40
    with pytest.raises(fresh.B05Error, match="plan_identity"):
        offline.verify(args)


def test_standalone_export_requires_reviewed_runner_bytes(
    sealed_run: tuple[argparse.Namespace, Path],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    args, _ = sealed_run
    exported = tmp_path / "export"
    runner = exported / fresh.RUNNER
    runner.parent.mkdir(parents=True)
    runner.write_bytes(b"approved runner version")
    monkeypatch.setattr(offline, "ROOT", exported)
    args.exported_runner_sha256 = fresh.sha256(runner.read_bytes())

    def no_git(_: str) -> str:
        pytest.fail("standalone verification must not require Git history")

    monkeypatch.setattr(offline, "runner_digest", no_git)
    assert offline.verify(args)["admitted_launches"] == 33
    runner.write_bytes(b"modified public runner")
    with pytest.raises(fresh.B05Error, match="exported_runner_identity"):
        offline.verify(args)
    args.exported_runner_sha256 = fresh.sha256(runner.read_bytes())
    with pytest.raises(fresh.B05Error, match="plan_identity"):
        offline.verify(args)


@pytest.mark.parametrize(
    ("change", "code"),
    [
        ("extra", "launch_inventory"),
        ("partial", "launch_inventory"),
        ("substituted_request", "request_bytes"),
        ("residual", "slot_admitted"),
        ("interruption", "evidence_inventory"),
        ("legacy", "unsupported_evidence_format"),
    ],
)
def test_sealed_run_refuses_incomplete_or_changed_evidence(
    sealed_run: tuple[argparse.Namespace, Path],
    change: str,
    code: str,
) -> None:
    args, capture = sealed_run
    if change == "extra":
        (capture / "unexpected").mkdir()
    elif change == "partial":
        (capture / "01-01.admitted.json").unlink()
    elif change == "substituted_request":
        (capture / "01-01.request.json").write_bytes((capture / "01-02.request.json").read_bytes())
    elif change == "residual":
        path = capture / "01-01.admitted.json"
        record = json.loads(path.read_bytes())
        record["residual_profiles"] = 1
        path.write_bytes(fresh.canonical_bytes(record))
    elif change == "interruption":
        (args.evidence / "failure.json").write_text("{}", encoding="utf-8")
    else:
        (args.evidence / "plan.json").write_text(
            '{"format":"ats-tci-fresh-virtual-time/1"}', encoding="utf-8"
        )
    with pytest.raises(fresh.B05Error, match=code):
        offline.verify(args)


def test_output_is_outside_both_checkouts_and_build(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ats, tci, build = (tmp_path / name for name in ("ats", "tci", "build"))
    for path in (ats, tci, build):
        path.mkdir()
    monkeypatch.setattr(fresh, "ROOT", ats)
    for path in (ats, tci, build):
        with pytest.raises(fresh.B05Error, match="output_inside_protected_root"):
            fresh.fresh_output(path / "new", tci, build)
    assert fresh.fresh_output(tmp_path / "run", tci, build) == tmp_path / "run"


def test_interruption_persists_armed_slot_and_scrubbed_failure(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ats, tci, build = (tmp_path / name for name in ("ats", "tci", "build"))
    runner = ats / fresh.RUNNER
    runner.parent.mkdir(parents=True)
    runner.write_bytes(b"runner")
    tci.mkdir()
    build.mkdir()
    cases, template = fresh.prepare_inputs()
    monkeypatch.setattr(fresh, "ROOT", ats)
    monkeypatch.setattr(fresh, "platform", SimpleNamespace(machine=lambda: "AMD64"))
    monkeypatch.setattr(
        fresh,
        "os",
        SimpleNamespace(
            name="nt",
            fsync=fresh.os.fsync,
            environ={"SystemRoot": "C:/Windows"},
        ),
    )
    monkeypatch.setattr(fresh, "absolute_local", lambda path, **_: path)
    monkeypatch.setattr(
        fresh, "checkout_commit", lambda path: fresh.COMMIT if path == tci else "1" * 40
    )
    monkeypatch.setattr(fresh, "runner_digest", lambda _: fresh.sha256(b"runner"))
    monkeypatch.setattr(fresh, "prepare_inputs", lambda: (cases, template))
    monkeypatch.setattr(
        fresh, "verify_build", lambda *_: (Path("C:/ats-fixture/bridge.exe"), {})
    )
    monkeypatch.setattr(fresh, "win32_api", lambda: object())
    monkeypatch.setattr(fresh, "FreshHostOperations", lambda *_, **__: object())

    def interrupt(*_: Any, **__: Any) -> None:
        raise KeyboardInterrupt("private payload")

    monkeypatch.setattr(fresh.WindowsIsolationBoundary, "execute", interrupt)
    output = tmp_path / "result"
    args = argparse.Namespace(
        tci_checkout=tci, bridge_build=build, output=output, bridge_sha256="2" * 64
    )
    with pytest.raises(fresh.B05Error, match="interrupted"):
        fresh.reproduce(args)
    assert {file.name for file in (output / "launches").iterdir()} == {
        "01-01.request.json",
        "01-01.armed.json",
    }
    failure = json.loads((output / "failure.json").read_bytes())
    assert failure == {
        "format": fresh.FORMAT,
        "status": "failed",
        "last_slot": "01-01",
        "admitted_launches": 0,
        "code": "interrupted",
        "plan_sha256": fresh.sha256((output / "plan.json").read_bytes()),
    }
    assert not (output / "receipt.json").exists()


@pytest.mark.parametrize("program", ["run", "verify"])
def test_cli_scrubs_diagnostics(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    program: str,
) -> None:
    def fail(*_: Any) -> None:
        raise ValueError("private payload")

    if program == "run":
        module = fresh
        arguments = [
            "--tci-checkout",
            "tci",
            "--bridge-build",
            "build",
            "--bridge-sha256",
            "hash",
            "--output",
            "output",
        ]
        monkeypatch.setattr(fresh, "reproduce", fail)
    else:
        module = offline
        arguments = [
            "--evidence",
            "evidence",
            "--bridge-sha256",
            "hash",
            "--ats-commit",
            "revision",
            "--receipt-sha256",
            "hash",
        ]
        monkeypatch.setattr(offline, "verify", fail)
    monkeypatch.setattr(sys, "argv", ["b05", *arguments])
    with pytest.raises(SystemExit) as exc:
        module.main()
    assert exc.value.code == 1
    output = capsys.readouterr()
    assert not output.out and "private payload" not in output.err
    assert output.err in {
        "B05 stopped: preflight_failure\n",
        "B05 verification stopped: verification_failure\n",
    }
