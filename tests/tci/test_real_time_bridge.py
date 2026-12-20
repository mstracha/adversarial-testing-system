"""Static tests for the pinned TCI real-thread native bridge source.

Nothing here compiles or executes the bridge. The tests read the source text and prove the
contract-only guarantees: a single TCI dependency, one bounded stdin document, one bounded stdout
child document, no file, network, shell, environment, dynamic-load, thread, clock, provider, or
retry capability, and a closed fail-closed exit taxonomy.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
BRIDGE_SOURCE = ROOT / "native" / "tci_real_time_bridge" / "main.cpp"
BRIDGE_CMAKE = ROOT / "native" / "tci_real_time_bridge" / "CMakeLists.txt"

PINNED_COMMIT = "f1b804f43ee8ba5d0a1b9cee15ec3fa6e6b444d1"
PROFILE_ID = "tci-real-thread-v1.0.1-candidate"

#: Every pinned declaration the bridge may name. Anything else in namespace teleoperation is a
#: contract violation: the bridge is wired to RealTimeHarness and its supporting types only.
ALLOWED_TCI_DECLARATIONS = frozenset(
    {
        "CommandResult",
        "ControlResult",
        "ControlTelemetrySample",
        "ControllerAffinityResult",
        "ControllerTimingSample",
        "ControllerWaitPreference",
        "ControllerWaitStrategy",
        "FaultReason",
        "InputTelemetrySample",
        "InterpolatorConfiguration",
        "InterpolatorState",
        "JointCount",
        "JointLimit",
        "JointLimits",
        "JointPositions",
        "RealTimeHarness",
        "RealTimeRunOutcome",
        "RealTimeRunResult",
        "RealTimeScenario",
        "RealTimeScheduledCommand",
        "ShutdownPhase",
    }
)


def source() -> str:
    return BRIDGE_SOURCE.read_text(encoding="utf-8")


def code() -> str:
    """Bridge source with every comment removed, so prose cannot satisfy a capability check."""
    text = re.sub(r"/\*.*?\*/", "", source(), flags=re.DOTALL)
    return re.sub(r"//[^\n]*", "", text)


def cmake() -> str:
    return BRIDGE_CMAKE.read_text(encoding="utf-8")


# ---------------------------------------------------------------------------
# Includes and TCI wiring
# ---------------------------------------------------------------------------


def test_bridge_includes_only_stdlib_and_the_pinned_harness_header() -> None:
    includes = re.findall(r"^#include <([^>]+)>", source(), flags=re.MULTILINE)
    assert includes.count("teleoperation/RealTimeHarness.hpp") == 1
    for header in includes:
        assert header == "teleoperation/RealTimeHarness.hpp" or not header.startswith(
            ("teleoperation/", "boost/", "nlohmann/")
        ), header
    for header in includes:
        if header != "teleoperation/RealTimeHarness.hpp":
            assert header in {
                "cerrno",
                "chrono",
                "cmath",
                "cstddef",
                "cstdint",
                "cstdio",
                "cstdlib",
                "limits",
                "optional",
                "string",
                "utility",
                "vector",
            }, header


def test_bridge_names_only_the_pinned_tci_declarations() -> None:
    used = set(re.findall(r"teleoperation::([A-Za-z_][A-Za-z_0-9]*)", source()))
    assert used <= ALLOWED_TCI_DECLARATIONS, used - ALLOWED_TCI_DECLARATIONS
    assert "RealTimeHarness" in used


def test_bridge_calls_only_the_pinned_harness_entry_point() -> None:
    text = source()
    assert "teleoperation::RealTimeHarness harness(joint_limits, configuration);" in text
    assert "const teleoperation::RealTimeRunResult result = harness.run(built);" in text
    assert text.count("harness.run(") == 1
    for forbidden in (
        "CommandInterpolator",
        "VirtualTimeHarness",
        "InterpolatorStateMachine",
        "ShutdownCoordinator::",
        ".reset(",
        ".advance(",
    ):
        assert forbidden not in text


def test_scenario_members_match_the_pinned_struct() -> None:
    text = source()
    for member in (
        "built.run_duration = std::chrono::nanoseconds(run_duration_ns);",
        "built.controller_period = std::chrono::nanoseconds(controller_period_ns);",
        "built.logger_poll_period = std::chrono::nanoseconds(logger_poll_period_ns);",
        "built.startup_delay = std::chrono::nanoseconds(startup_delay_ns);",
        "built.maximum_controller_ticks = static_cast<std::size_t>(maximum_controller_ticks);",
        "built.controller_wait_preference = build_wait_preference(scenario);",
        "built.controller_logical_processor =",
        "built.commands = build_commands(request);",
    ):
        assert member in text, member


# ---------------------------------------------------------------------------
# Forbidden capability surface
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "forbidden",
    [
        # files and paths
        "std::ofstream",
        "std::ifstream",
        "std::fstream",
        "fopen",
        "freopen",
        "tmpfile",
        "remove(",
        "rename(",
        "std::filesystem",
        "CreateFile",
        "LoadLibrary",
        "dlopen",
        "SetEnvironment",
        "getenv",
        "GetEnvironmentVariable",
        # process and shell
        "system(",
        "popen",
        "std::system",
        "CreateProcess",
        "ShellExecute",
        "fork",
        "execv",
        "posix_spawn",
        "std::thread",
        "std::async",
        "std::this_thread",
        # network
        "socket",
        "connect(",
        "WinHttp",
        "curl",
        "getaddrinfo",
        "send(",
        "recv(",
        # nondeterminism and host inspection
        "std::rand",
        "rand()",
        "srand",
        "std::random_device",
        "steady_clock",
        "system_clock",
        "high_resolution_clock",
        "std::time(",
        "localtime",
        "GetTickCount",
        "QueryPerformanceCounter",
        "GetSystemInfo",
        "GetProcessAffinityMask",
        "SetThreadAffinityMask",
        # provider/model hooks
        "api_key",
        "token",
        "provider",
        "retry",
        "fallback",
        "backoff",
    ],
)
def test_bridge_contains_no_forbidden_api(forbidden: str) -> None:
    assert forbidden not in code()


def test_bridge_reads_only_stdin_and_writes_only_stdout() -> None:
    text = code()
    assert text.count("stdin") >= 1
    assert "stderr" not in text
    assert "std::fwrite" in text
    assert "std::fflush(stdout)" in text
    assert "std::cin" not in text  # bounded fread, not stream extraction


def test_entry_point_ignores_arguments_and_environment() -> None:
    text = code()
    assert "int main() {" in text
    assert "argc" not in text
    assert "argv" not in text
    assert "envp" not in text


def test_identity_is_compiled_in_and_has_no_default() -> None:
    text = source()
    assert "#if !defined(ATS_TCI_PROFILE_ID) || !defined(ATS_TCI_SOURCE_COMMIT)" in text
    assert '#error "the bridge requires a compiled-in target profile' in text
    assert 'constexpr const char* kProfileId = ATS_TCI_PROFILE_ID;' in text
    assert 'constexpr const char* kSourceCommit = ATS_TCI_SOURCE_COMMIT;' in text
    assert re.search(r'#define ATS_TCI_PROFILE_ID', text) is None


def test_identity_mismatch_is_rejected_before_the_harness_is_constructed() -> None:
    text = source()
    rejection = text.index('as_string(member(member(request, "target"), "commit")) != kSourceCommit')
    construction = text.index("teleoperation::RealTimeHarness harness(")
    assert rejection < construction


# ---------------------------------------------------------------------------
# Bounded transport and emission
# ---------------------------------------------------------------------------


def test_transport_and_output_are_bounded() -> None:
    text = source()
    assert "constexpr std::size_t kMaxStdinBytes = 1u << 20;" in text
    assert "constexpr std::size_t kMaxStdoutBytes = 1u << 22;" in text
    assert "constexpr std::size_t kMaxDepth = 64;" in text
    assert "constexpr std::size_t kMaxTelemetrySamples = 2048;" in text
    assert "kMaxStdinBytes" in text[text.index("read_stdin_bounded") :]
    assert "document.size() > kMaxStdoutBytes" in text


def test_reader_rejects_the_strict_transport_rules() -> None:
    text = source()
    for phrase in (
        "duplicate member",
        "trailing data",
        "malformed UTF-8",
        "surrogate",
        "overlong",
        "incomplete",
    ):
        assert phrase in text, phrase
    assert "parse_constant" not in text  # hand parser, not a permissive library


def test_emission_is_deterministic_and_closed() -> None:
    text = code()
    assert 'write_string(sink, "contract_version", "tci-rt-child/1");' in text
    assert "write_escaped" in text
    assert "write_double" in text
    assert "std::setprecision" not in text
    assert "std::endl" not in text
    assert "std::sort" not in text
    assert "std::random" not in text


def test_trajectory_evidence_is_reason_gated() -> None:
    text = source()
    assert "if (is_trajectory_reason(sample.fault_reason)) {" in text
    assert 'write_null(sink, "trajectory_failure_time_seconds");' in text
    assert 'write_null(sink, "trajectory_failure_value");' in text


def test_capture_completeness_derives_from_drops() -> None:
    text = source()
    assert "result.dropped_input_telemetry_count == 0" in text
    assert "result.dropped_control_telemetry_count == 0" in text


def test_exit_taxonomy_is_closed_and_fail_closed() -> None:
    text = source()
    for code in (
        "constexpr int kExitOk = 0;",
        "constexpr int kExitRequestInvalid = 2;",
        "constexpr int kExitHarnessFailure = 3;",
        "constexpr int kExitOutputLimit = 4;",
        "constexpr int kExitInternal = 5;",
    ):
        assert code in text
    assert "catch (const Rejection& rejection)" in text
    assert "return rejection.code;" in text
    assert "catch (...)" in text
    # no partial child document: emission happens once, after the run succeeded
    assert text.count("std::fwrite") == 1


# ---------------------------------------------------------------------------
# CMake pin
# ---------------------------------------------------------------------------


def test_cmake_pins_the_corrected_candidate_and_links_only_tci() -> None:
    text = cmake()
    assert PINNED_COMMIT in text
    assert PROFILE_ID in text
    assert "tci-virtual-time" not in text
    assert "bb3f6e83f5fa74fa743cfc0ea526429bc9d37d87" not in text
    assert "FetchContent" not in text
    assert "find_package" not in text
    assert "add_library" not in text
    assert "target_link_libraries(ats_tci_real_time_bridge PRIVATE teleoperation_command_interpolator)" in text
    assert 'set(CMAKE_MSVC_RUNTIME_LIBRARY "MultiThreaded$<$<CONFIG:Debug>:Debug>")' in text
    assert "cxx_std_17" in text


def test_cmake_static_runtime_policy_precedes_the_pinned_subdirectory() -> None:
    lines = cmake().splitlines()
    policy = next(
        index
        for index, line in enumerate(lines)
        if line.startswith('set(CMAKE_MSVC_RUNTIME_LIBRARY ')
    )
    add_subdirectory = next(
        index for index, line in enumerate(lines) if "add_subdirectory(" in line
    )
    assert policy < add_subdirectory


def test_cmake_rejects_an_unselected_or_foreign_profile() -> None:
    text = cmake()
    assert 'set(TARGET_PROFILE "" CACHE STRING' in text
    assert "TARGET_PROFILE must name a reviewed real-thread target identity" in text
    assert "TCI_SOURCE_COMMIT does not match the reviewed commit" in text
    assert "TCI_SOURCE_DIR must be an explicit absolute pinned checkout" in text
    assert "TCI_SOURCE_DIR is not a complete checkout" in text
