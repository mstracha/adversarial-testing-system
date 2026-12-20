"""Run the fixed TASK-019 r5 virtual-time corpus in fresh Windows isolation."""

from __future__ import annotations

import argparse
import copy
import ctypes
import hashlib
import os
import platform
import re
import stat
import subprocess
from pathlib import Path, PureWindowsPath
from typing import Any, Never
from uuid import uuid4

from jsonschema.exceptions import ValidationError  # type: ignore[import-untyped]

from adversarial_testing.adapters.tci.contract import (
    CANDIDATE_SCHEMAS,
    MAX_STDOUT_BYTES,
    ValidatedRequest,
    child_document_semantic_errors,
    load_strict_json,
    result_schema_validator,
    validate_request_bytes,
)
from adversarial_testing.adapters.tci.process import (
    LaunchSpec,
    ProcessLimits,
    TransientProcessResult,
)
from adversarial_testing.adapters.tci.windows import WindowsIsolationBoundary
from adversarial_testing.adapters.tci.windows_native import (
    MAX_EXECUTABLE_BYTES,
    TREE_TERMINATION_WAIT_MS,
    HostJob,
    WindowsHostOperations,
    win32_api,
)
from adversarial_testing.schema.canonical import canonical_bytes
from adversarial_testing.tci.corpus import CANDIDATE_MANIFEST_LINEAGE, load_corpus_bytes

ROOT = Path(__file__).resolve().parents[1]
COMMIT = "f1b804f43ee8ba5d0a1b9cee15ec3fa6e6b444d1"
PROFILE = "tci-virtual-time-v1.0.1-candidate"
COMPILER = "19.50.35720.0"
REPETITIONS = 3
SCENARIO_COUNT = 11
BRIDGE = "ats_tci_virtual_time_bridge"
RUNNER = "tools/reproduce_tci_virtual_time.py"
FORMAT = "ats-tci-fresh-virtual-time/2"
BOUNDARY = "local-software-only-virtual-time"
MAX_RECORD_BYTES = 128 * 1024
BUILD_BINDINGS = (
    "cmake_cache_sha256",
    "compiler_record_sha256",
    "bridge_flags_sha256",
    "library_flags_sha256",
)
CATALOG = "catalogs/tci/virtual-time-corpus.v2.json"
MANIFEST = "catalogs/tci/virtual-time-corpus.v2.v1.0.1-candidate.manifest.json"
TEMPLATE = "tests/fixtures/tci/valid-request-v1.0.1-candidate.json"
FROZEN_FILES = {
    CATALOG: "b09b41db48b324b188c5584327a5b5734d53081ad911c564862c76f29313dd7c",
    MANIFEST: "e58e4a211fbffca830862e05d347179920af31d6658f9b746417ea85edbfa80b",
    TEMPLATE: "d632410e60858cd1bd11ee1d0067e20345ab219cf54c2af9bd35f621fa5eaed9",
    "schemas/tci/virtual-time-request-v1.0.1-candidate.schema.json": "4bd4bbfdac07060e8f8858efcfb4b1b5fac550e22a3685387615ae3285343f6d",
    "schemas/tci/virtual-time-result-v1.0.1-candidate.schema.json": "bbead2317183528301a3514fd95d94b9dff381ac1ff8dea657484f87d7d66817",
}


class B05Error(ValueError):
    """A fixed public diagnostic without argument values or host details."""


class B05Parser(argparse.ArgumentParser):
    def error(self, message: str) -> Never:
        self.exit(2, "B05 stopped: invalid_arguments\n")


def require(condition: bool, reason: str) -> None:
    if not condition:
        raise B05Error(reason)


def failure_code(exc: BaseException, fallback: str) -> str:
    if isinstance(exc, KeyboardInterrupt):
        return "interrupted"
    if isinstance(exc, B05Error):
        return str(exc)
    return fallback


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def git(path: Path, *args: str) -> bytes:
    return subprocess.run(
        ["git", "--no-optional-locks", "-C", str(path), *args],
        check=True,
        capture_output=True,
        timeout=10,
        env={**os.environ, "GIT_ALLOW_PROTOCOL": "", "GIT_NO_LAZY_FETCH": "1"},
    ).stdout


def checkout_commit(path: Path) -> str:
    top = git(path, "rev-parse", "--show-toplevel").decode("utf-8").strip()
    require(Path(top).resolve() == path, "checkout_root")
    head = git(path, "rev-parse", "HEAD").decode("ascii").strip()
    require(re.fullmatch("[0-9a-f]{40}", head) is not None, "checkout_identity")
    require(not git(path, "status", "--porcelain=v1", "--untracked-files=all"), "checkout_dirty")
    return head


def runner_digest(commit: str) -> str:
    require(re.fullmatch("[0-9a-f]{40}", commit) is not None, "ats_revision_format")
    require(
        git(ROOT, "rev-parse", f"{commit}^{{commit}}").strip() == commit.encode("ascii"),
        "ats_revision",
    )
    blob = git(ROOT, "show", f"{commit}:{RUNNER}")
    require(f'FORMAT = "{FORMAT}"'.encode("ascii") in blob, "ats_runner_format")
    return sha256(blob)


def is_reparse(path: Path) -> bool:
    try:
        info = path.lstat()
    except FileNotFoundError:
        return False
    return path.is_symlink() or bool(
        getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    )


def absolute_local(path: Path, *, exists: bool = True) -> Path:
    require(path.is_absolute() and not str(path).startswith("\\\\"), "absolute_local_path_required")
    if os.name == "nt":
        require(re.fullmatch(r"[A-Za-z]:\\", path.anchor) is not None, "local_fixed_drive")
        # Do not probe path contents on mapped network drives.
        drive_type = ctypes.windll.kernel32.GetDriveTypeW(ctypes.c_wchar_p(path.anchor))
        require(drive_type == 3, "local_fixed_drive")
    require(not any(is_reparse(part) for part in (path, *path.parents)), "linked_path")
    resolved = path.resolve(strict=exists)
    require(path == resolved, "aliased_path")
    return resolved


def fresh_output(path: Path, tci: Path, build: Path) -> Path:
    output = absolute_local(path, exists=False)
    require(
        not any(output.is_relative_to(base) for base in (ROOT, tci, build)),
        "output_inside_protected_root",
    )
    require(not output.exists() and output.parent.is_dir(), "fresh_output_with_existing_parent")
    return output


def read_bounded(path: Path, limit: int = MAX_RECORD_BYTES) -> bytes:
    require(not is_reparse(path) and path.is_file(), "artifact_file")
    with path.open("rb") as stream:
        data = stream.read(limit + 1)
    require(len(data) <= limit, "artifact_limit")
    return data


def prepare_inputs() -> tuple[list[dict[str, Any]], dict[str, Any]]:
    contents = {name: (ROOT / name).read_bytes() for name in FROZEN_FILES}
    require(
        {name: sha256(data) for name, data in contents.items()} == FROZEN_FILES, "frozen_inputs"
    )
    corpus, _ = load_corpus_bytes(
        contents[CATALOG], contents[MANIFEST], lineage=CANDIDATE_MANIFEST_LINEAGE
    )
    scenarios = corpus["scenarios"]
    require(len(scenarios) == SCENARIO_COUNT, "scenario_count")
    return scenarios, load_strict_json(contents[TEMPLATE], max_bytes=MAX_STDOUT_BYTES)


def verify_build(build: Path, tci: Path, digest: str) -> tuple[Path, dict[str, str]]:
    require(re.fullmatch("[0-9a-f]{64}", digest) is not None, "bridge_digest_format")
    cache_bytes = read_bounded(absolute_local(build / "CMakeCache.txt"))
    cache = dict(re.findall(r"(?m)^(\w+):\w+=([^\r\n]*)", cache_bytes.decode("utf-8")))
    for key, expected in {
        "TARGET_PROFILE": PROFILE,
        "TCI_SOURCE_COMMIT": COMMIT,
        "CMAKE_BUILD_TYPE": "Release",
        "CMAKE_GENERATOR": "NMake Makefiles",
        "BUILD_TESTING": "OFF",
    }.items():
        require(cache.get(key) == expected, "build_identity")
    require(Path(cache.get("TCI_SOURCE_DIR", "")).resolve() == tci, "build_tci_checkout")
    require(
        Path(cache.get("CMAKE_HOME_DIRECTORY", "")).resolve()
        == ROOT / "native/tci_virtual_time_bridge",
        "build_ats_source",
    )
    compiler_records = list(build.glob("CMakeFiles/*/CMakeCXXCompiler.cmake"))
    require(len(compiler_records) == 1, "build_compiler_record")
    compiler_bytes = read_bounded(absolute_local(compiler_records[0]))
    require(
        f'set(CMAKE_CXX_COMPILER_VERSION "{COMPILER}")'.encode() in compiler_bytes, "build_compiler"
    )
    bindings = {
        "cmake_cache_sha256": sha256(cache_bytes),
        "compiler_record_sha256": sha256(compiler_bytes),
    }
    bridge_flags = build / f"CMakeFiles/{BRIDGE}.dir/flags.make"
    library_flags = build / "tci/CMakeFiles/teleoperation_command_interpolator.dir/flags.make"
    for label, path in (("bridge", bridge_flags), ("library", library_flags)):
        data = read_bounded(absolute_local(path))
        flags = re.search(rb"(?m)^CXX_FLAGS = (.*)", data)
        require(flags is not None, "build_flags")
        assert flags is not None
        runtime = [
            flag.lower().replace(b"-", b"/", 1)
            for flag in flags[1].split()
            if re.fullmatch(rb"[-/]m[dt]d?", flag.lower())
        ]
        require(runtime == [b"/mt"] and b"/Z7" in flags[1].split(), "build_runtime")
        bindings[f"{label}_flags_sha256"] = sha256(data)
    executable = absolute_local(build / f"{BRIDGE}.exe")
    require(
        sha256(read_bounded(executable, MAX_EXECUTABLE_BYTES)) == digest, "bridge_byte_identity"
    )
    return executable, bindings


class FreshHostOperations(WindowsHostOperations):
    """Measure exit with the owned process handle after closing the one-process job."""

    post_close_exit = False
    stderr_empty = False

    def resume_and_drain(
        self,
        process: object,
        job: object,
        limits: ProcessLimits,
        cancellation_requested: bool,
    ) -> TransientProcessResult:
        result = super().resume_and_drain(process, job, limits, cancellation_requested)
        self.stderr_empty = not result.stderr and not result.stderr_limit_exceeded
        return result

    def cleanup(
        self,
        process: object | None,
        job: object | None,
        sandbox: object | None,
        appcontainer: object | None,
        appcontainer_name: str,
    ) -> bool:
        self.post_close_exit = False
        remaining = job
        try:
            if (
                isinstance(job, HostJob)
                and job.process is process
                and self.api.close_handle(job.handle)
            ):
                remaining = None
                self.post_close_exit = (
                    self.api.wait(job.process.started.process_handle, TREE_TERMINATION_WAIT_MS)
                    == "signaled"
                )
        finally:
            cleaned = super().cleanup(process, remaining, sandbox, appcontainer, appcontainer_name)
        return cleaned and self.post_close_exit


def check_child(stdout: bytes, expectation: dict[str, Any], validate: Any) -> None:
    child = load_strict_json(stdout, max_bytes=MAX_STDOUT_BYTES)
    require(not child_document_semantic_errors(child), "invalid_child_document")
    try:
        for section in ("run", "evidence"):
            validate[section].validate(child[section])
    except ValidationError:
        raise B05Error("child_schema") from None
    run, evidence = child["run"], child["evidence"]
    require(
        evidence["capture"] == {"input_complete": True, "control_complete": True},
        "capture_incomplete",
    )
    require(
        run["dropped_input_telemetry_count"] == run["dropped_control_telemetry_count"] == 0
        and run["delivered_command_count"] == len(evidence["input_telemetry"])
        and run["controller_tick_count"] == len(evidence["control_telemetry"]),
        "telemetry_mismatch",
    )
    projection = {
        "process_disposition": "exited",
        "run_outcome": run["outcome"],
        "final_state": run["final_state"],
        "fault_reason": run["fault_reason"],
        "input_results": [row["result"] for row in evidence["input_telemetry"]],
    }
    require(projection == expectation, "mechanical_expectation")


def write_new(path: Path, data: bytes) -> str:
    require(len(data) <= MAX_STDOUT_BYTES, "artifact_limit")
    with path.open("xb") as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    require(path.read_bytes() == data, "evidence_write")
    return sha256(data)


def result_sections() -> dict[str, Any]:
    validator = result_schema_validator(CANDIDATE_SCHEMAS)
    return {
        name: validator.evolve(
            schema={
                "$defs": validator.schema["$defs"],
                "$ref": f"#/$defs/{name}",
            }
        )
        for name in ("run", "evidence")
    }


def plan_record(
    run_id: str,
    ats_commit: str,
    ats_runner_sha256: str,
    bridge_sha256: str,
    build_bindings: dict[str, str],
) -> dict[str, Any]:
    return {
        "format": FORMAT,
        "run_id": run_id,
        "ats_commit": ats_commit,
        "ats_runner_sha256": ats_runner_sha256,
        "tci_commit": COMMIT,
        "profile_id": PROFILE,
        "profile_digest": CANDIDATE_MANIFEST_LINEAGE.profile_digest,
        "contract_digest": CANDIDATE_MANIFEST_LINEAGE.contract_digest,
        "bridge_sha256": bridge_sha256,
        "compiler": COMPILER,
        "build_type": "Release",
        "generator": "NMake Makefiles",
        "runtime": "/MT",
        "build_bindings": build_bindings,
        "frozen_file_sha256": FROZEN_FILES,
        "boundary": BOUNDARY,
        "scenario_count": SCENARIO_COUNT,
        "repetitions": REPETITIONS,
        "retries": 0,
    }


def expected_request(
    template: dict[str, Any],
    case: dict[str, Any],
    plan: dict[str, Any],
    slot: str,
) -> ValidatedRequest:
    document = copy.deepcopy(template)
    document["request_id"] = f"tci-b05-{plan['run_id']}-{slot}"
    document["executable"]["executable_digest"] = plan["bridge_sha256"]
    document["scenario"] = case["scenario"]
    return validate_request_bytes(canonical_bytes(document))


def started_slot(
    plan_sha256: str,
    slot: str,
    scenario: str,
    repetition: int,
    request_sha256: str,
) -> dict[str, Any]:
    return {
        "state": "armed",
        "plan_sha256": plan_sha256,
        "slot": slot,
        "scenario": scenario,
        "repetition": repetition,
        "request_sha256": request_sha256,
    }


def admitted_slot(armed_sha256: str, child_sha256: str) -> dict[str, Any]:
    return {
        "state": "admitted",
        "armed_sha256": armed_sha256,
        "child_sha256": child_sha256,
        "exit_code": 0,
        "stderr_bytes": 0,
        "post_close_exit": True,
        "residual_processes": 0,
        "residual_profiles": 0,
        "residual_sandboxes": 0,
    }


def success_receipt(plan_sha256: str, rows: list[dict[str, Any]]) -> dict[str, Any]:
    bindings = {"plan_sha256": plan_sha256, "runs": rows}
    return {
        "format": FORMAT,
        "status": "passed",
        **bindings,
        "admitted_launches": len(rows),
        "deterministic_scenarios": SCENARIO_COUNT,
        "exact_expectations": SCENARIO_COUNT,
        "evidence_sha256": sha256(canonical_bytes(bindings)),
    }


def reproduce(args: argparse.Namespace) -> dict[str, Any]:
    require(os.name == "nt" and platform.machine().upper() == "AMD64", "windows_x64_required")
    tci = absolute_local(args.tci_checkout)
    build = absolute_local(args.bridge_build)
    output = fresh_output(args.output, tci, build)
    ats_commit = checkout_commit(ROOT)
    ats_runner_sha256 = runner_digest(ats_commit)
    require(sha256(read_bounded(ROOT / RUNNER)) == ats_runner_sha256, "ats_runner_identity")
    require(checkout_commit(tci) == COMMIT, "tci_checkout_identity")
    scenarios, template = prepare_inputs()
    executable, build_bindings = verify_build(build, tci, args.bridge_sha256)
    sections = result_sections()
    api = win32_api()
    limits = ProcessLimits()
    root = os.environ["SystemRoot"]
    image = PureWindowsPath(executable)
    identity = plan_record(
        uuid4().hex, ats_commit, ats_runner_sha256, args.bridge_sha256, build_bindings
    )
    output.mkdir(exist_ok=False)
    sandboxes = output / "sandboxes"
    capture = output / "launches"
    rows: list[dict[str, Any]] = []
    plan_sha256: str | None = None
    current = "prelaunch"
    try:
        plan_sha256 = write_new(output / "plan.json", canonical_bytes(identity))
        sandboxes.mkdir()
        capture.mkdir()
        for index, case in enumerate(scenarios, 1):
            child_digests = set()
            for repetition in range(1, REPETITIONS + 1):
                current = f"{index:02d}-{repetition:02d}"
                request = expected_request(template, case, identity, current)
                appcontainer = f"ats-tci-{request.digest[:32]}"
                operations = FreshHostOperations(
                    api,
                    executable=image,
                    sandbox_parent=PureWindowsPath(sandboxes),
                    sandbox_name=f"sbx-{current}",
                    expected_digest=args.bridge_sha256,
                    limits=limits,
                )
                spec = LaunchSpec(
                    image,
                    args.bridge_sha256,
                    request.data["build"]["build_id"],
                    appcontainer,
                    (("SYSTEMROOT", root), ("WINDIR", root)),
                )
                write_new(capture / f"{current}.request.json", request.canonical)
                armed = started_slot(
                    plan_sha256, current, case["scenario_id"], repetition, request.digest
                )
                armed_sha256 = write_new(capture / f"{current}.armed.json", canonical_bytes(armed))
                result = WindowsIsolationBoundary(operations).execute(request, spec, limits=limits)
                profile_absent = not operations.appcontainer_profile_exists(appcontainer)
                sandbox_absent = not any(sandboxes.iterdir())
                require(
                    result.disposition == "completed"
                    and result.exit_code == 0
                    and operations.stderr_empty
                    and operations.post_close_exit
                    and profile_absent
                    and sandbox_absent,
                    "launch_or_cleanup",
                )
                check_child(result.stdout, case["expectation"], sections)
                digest = write_new(capture / f"{current}.child.json", result.stdout)
                require(digest == result.stdout_sha256, "stdout_identity")
                child_digests.add(digest)
                admitted_sha256 = write_new(
                    capture / f"{current}.admitted.json",
                    canonical_bytes(admitted_slot(armed_sha256, digest)),
                )
                rows.append(
                    {
                        "slot": current,
                        "request_sha256": request.digest,
                        "child_sha256": digest,
                        "armed_sha256": armed_sha256,
                        "admitted_sha256": admitted_sha256,
                    }
                )
            require(len(child_digests) == 1, "nondeterministic_scenario")
        require(len(rows) == SCENARIO_COUNT * REPETITIONS, "launch_count")
        require(
            checkout_commit(tci) == COMMIT and checkout_commit(ROOT) == ats_commit,
            "postrun_identity",
        )
        require(
            verify_build(build, tci, args.bridge_sha256)[1] == build_bindings,
            "postrun_build_identity",
        )
        sandboxes.rmdir()
        receipt = success_receipt(plan_sha256, rows)
        digest = write_new(output / "receipt.json", canonical_bytes(receipt))
    except (Exception, KeyboardInterrupt) as exc:  # noqa: BLE001
        # Record failures at the evidence boundary even if the host or a dependency raises.
        code = failure_code(exc, "execution_failure")
        write_new(
            output / "failure.json",
            canonical_bytes(
                {
                    "format": FORMAT,
                    "status": "failed",
                    "plan_sha256": plan_sha256,
                    "last_slot": current,
                    "admitted_launches": len(rows),
                    "code": code,
                }
            ),
        )
        raise B05Error(code) from None
    return {
        "status": "passed",
        "admitted_launches": len(rows),
        "evidence_sha256": receipt["evidence_sha256"],
        "receipt_sha256": digest,
    }


def main() -> None:
    parser = B05Parser(description=__doc__)
    parser.add_argument("--tci-checkout", type=Path, required=True)
    parser.add_argument("--bridge-build", type=Path, required=True)
    parser.add_argument("--bridge-sha256", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        print(canonical_bytes(reproduce(args)).decode())
    except (Exception, KeyboardInterrupt) as exc:  # noqa: BLE001
        # The CLI must not print a dependency exception, traceback, or argument value.
        parser.exit(1, f"B05 stopped: {failure_code(exc, 'preflight_failure')}\n")


if __name__ == "__main__":
    main()
