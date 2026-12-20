// Pinned TCI real-thread native bridge.
//
// One process serves exactly one canonical request read from stdin. The bridge links an
// unmodified public Teleoperation Command Interpolator checkout and runs only the real-thread
// RealTimeHarness. It calls no other TCI entry point, opens no file, opens no socket, reads no
// environment value, reads no command line, loads no library or path, and retries nothing. On
// success it emits exactly one closed bounded internal child document on stdout:
//
//   {"contract_version":"tci-rt-child/1","run":{...},"evidence":{...}}
//
// Exactly one immutable target identity is compiled in: the locally corrected v1.0.1 candidate
// checkout. It is a local candidate identity, never a published release. The bridge carries that
// identity as compile-time constants, refuses any request that selects a different profile or a
// different source commit, and refuses to run the harness at all when the request's target
// identity does not match the source it was linked against. There is no fallback target.
//
// That child document is not the TASK-024 result envelope. The trusted Python host computes
// stdout facts, binds identities, constructs and validates the final envelope, and exposes only
// validated content-bound evidence. The child never carries a path, command, environment value,
// digest of itself, or any self-referential claim.
//
// The timing members are portable scheduler observations produced by the pinned harness on the
// host that runs it. They are not a hard-real-time guarantee, not a safety or hardware claim, and
// not a performance-envelope verdict: this bridge interprets nothing and declares nothing.
//
// The JSON reader and writer below are implemented directly in this file. No fetched, ambient, or
// package-discovered parser is used. The reader rejects duplicate object members, malformed UTF-8
// (including overlong forms, surrogates, values above U+10FFFF, and incomplete sequences),
// unsupported escape sequences, unescaped control characters, non-finite number literals, leading
// zeros, exponents that make a value non-finite, excessive nesting depth, excessive collection or
// string size, any JSON type it does not consume, and trailing data after the single top-level
// value.

#include <cerrno>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <limits>
#include <optional>
#include <string>
#include <utility>
#include <vector>

#include <teleoperation/RealTimeHarness.hpp>

namespace {

// ---------------------------------------------------------------------------
// Frozen transport bounds (docs/contracts/tci-real-time-bridge-v1.md)
// ---------------------------------------------------------------------------

// The compiled-in target identity. CMake supplies both macros and verifies the linked checkout is
// exactly the pinned commit; there is no default, so an unselected build does not compile.
#if !defined(ATS_TCI_PROFILE_ID) || !defined(ATS_TCI_SOURCE_COMMIT)
#error "the bridge requires a compiled-in target profile: configure with -DTARGET_PROFILE"
#endif

constexpr const char* kProfileId = ATS_TCI_PROFILE_ID;
constexpr const char* kSourceCommit = ATS_TCI_SOURCE_COMMIT;

constexpr std::size_t kMaxStdinBytes = 1u << 20;   // 1 MiB canonical request
constexpr std::size_t kMaxStdoutBytes = 1u << 22;  // 4 MiB child document
constexpr std::size_t kMaxDepth = 64;
constexpr std::size_t kMaxStringBytes = 4096;
constexpr std::size_t kMaxCollectionItems = 4096;
constexpr std::size_t kMaxTelemetrySamples = 2048;
constexpr std::size_t kMaxControllerTicks = 10000000;

// Every duration the bridge can hand the pinned harness is a signed nanosecond count. The
// contract ceiling is one order of magnitude below int64 nanoseconds, so a valid request can
// never wrap when the bridge sums the startup delay and the run duration.
constexpr std::int64_t kMaxDurationNs = 1000000000000;
constexpr std::int64_t kMaxConfigurationSumNs = 2000000000000;
constexpr std::int64_t kMaxControllerTimeNs = 4000000000000000;

// The pinned Windows controller affinity is SetThreadAffinityMask with a pointer-width mask, so
// logical processor indices at or above 64 are unrepresentable. The closed ceiling here matches
// the frozen request schema; the applied outcome stays an observation.
constexpr std::int64_t kMaxAffinityLogicalProcessor = 63;

// Closed exit taxonomy. The host maps these onto frozen process facts; nothing here retries, and
// no exit path writes a partial child document.
constexpr int kExitOk = 0;
constexpr int kExitRequestInvalid = 2;
constexpr int kExitHarnessFailure = 3;
constexpr int kExitOutputLimit = 4;
constexpr int kExitInternal = 5;

// ---------------------------------------------------------------------------
// Bounded JSON value
// ---------------------------------------------------------------------------

enum class Kind : std::uint8_t { Null, Bool, Int, Real, String, Array, Object };

// Recursive value ordering. A value owns its members only through std::vector, which the standard
// permits to hold an incomplete type, so a forward-declared Member may be named by Value. Member
// in turn stores a Value by value and therefore must be defined only after Value is complete.
struct Member;

struct Value {
    Kind kind = Kind::Null;
    bool boolean = false;
    std::int64_t integer = 0;
    double real = 0.0;
    std::string string;
    std::vector<Value> array;
    std::vector<Member> object;
};

struct Member {
    std::string key;
    Value value;
};

// A rejection is terminal: the bridge emits no child document and exits nonzero.
struct Rejection {
    int code;
};

[[noreturn]] void reject(int code) { throw Rejection{code}; }

// ---------------------------------------------------------------------------
// Strict bounded JSON reader
// ---------------------------------------------------------------------------

class Reader {
public:
    explicit Reader(std::string input) : input_(std::move(input)) {}

    Value read_document() {
        skip_whitespace();
        Value value = read_value(0);
        skip_whitespace();
        if (position_ != input_.size()) {
            reject(kExitRequestInvalid);  // trailing data after one document
        }
        return value;
    }

private:
    bool at_end() const { return position_ >= input_.size(); }
    char peek() const { return at_end() ? '\0' : input_[position_]; }

    void skip_whitespace() {
        while (!at_end()) {
            const char character = input_[position_];
            if (character != ' ' && character != '\t' && character != '\n' && character != '\r') {
                return;
            }
            ++position_;
        }
    }

    bool literal(const char* text) {
        const std::size_t length = std::string(text).size();
        if (input_.compare(position_, length, text) != 0) {
            return false;
        }
        position_ += length;
        return true;
    }

    Value read_value(std::size_t depth) {
        if (depth > kMaxDepth) {
            reject(kExitRequestInvalid);
        }
        if (at_end()) {
            reject(kExitRequestInvalid);
        }
        switch (peek()) {
            case '{':
                return read_object(depth);
            case '[':
                return read_array(depth);
            case '"': {
                Value value;
                value.kind = Kind::String;
                value.string = read_string();
                return value;
            }
            case 't':
                if (!literal("true")) {
                    reject(kExitRequestInvalid);
                }
                {
                    Value value;
                    value.kind = Kind::Bool;
                    value.boolean = true;
                    return value;
                }
            case 'f':
                if (!literal("false")) {
                    reject(kExitRequestInvalid);
                }
                {
                    Value value;
                    value.kind = Kind::Bool;
                    value.boolean = false;
                    return value;
                }
            case 'n':
                if (!literal("null")) {
                    reject(kExitRequestInvalid);
                }
                return Value{};
            default:
                return read_number();
        }
    }

    // Strict UTF-8 validation is structural: continuation, lead-byte ranges, overlong forms,
    // surrogates, and >U+10FFFF are all rejected here, byte-exactly.
    void read_utf8_sequence() {
        const auto byte = static_cast<unsigned char>(input_[position_]);
        std::size_t extra = 0;
        std::uint32_t minimum = 0;
        std::uint32_t code_point = 0;
        if (byte < 0x80) {
            ++position_;
            return;
        } else if ((byte & 0xE0u) == 0xC0u) {
            extra = 1;
            minimum = 0x80u;
            code_point = byte & 0x1Fu;
        } else if ((byte & 0xF0u) == 0xE0u) {
            extra = 2;
            minimum = 0x800u;
            code_point = byte & 0x0Fu;
        } else if ((byte & 0xF8u) == 0xF0u) {
            extra = 3;
            minimum = 0x10000u;
            code_point = byte & 0x07u;
        } else {
            reject(kExitRequestInvalid);  // invalid lead byte
        }
        if (position_ + extra >= input_.size()) {
            reject(kExitRequestInvalid);  // incomplete sequence
        }
        for (std::size_t index = 1; index <= extra; ++index) {
            const auto next = static_cast<unsigned char>(input_[position_ + index]);
            if ((next & 0xC0u) != 0x80u) {
                reject(kExitRequestInvalid);  // bad continuation byte
            }
            code_point = (code_point << 6) | (next & 0x3Fu);
        }
        if (code_point < minimum || code_point > 0x10FFFFu ||
            (code_point >= 0xD800u && code_point <= 0xDFFFu)) {
            reject(kExitRequestInvalid);  // overlong, out of range, or surrogate
        }
        position_ += extra + 1;
    }

    std::string read_string() {
        if (peek() != '"') {
            reject(kExitRequestInvalid);
        }
        ++position_;
        std::string out;
        while (true) {
            if (at_end()) {
                reject(kExitRequestInvalid);  // unterminated string
            }
            const auto byte = static_cast<unsigned char>(input_[position_]);
            if (byte == '"') {
                ++position_;
                break;
            }
            if (out.size() >= kMaxStringBytes) {
                reject(kExitRequestInvalid);
            }
            if (byte == '\\') {
                ++position_;
                if (at_end()) {
                    reject(kExitRequestInvalid);
                }
                const char escape = input_[position_++];
                char replacement = 0;
                switch (escape) {
                    case '"': replacement = '"'; break;
                    case '\\': replacement = '\\'; break;
                    case '/': replacement = '/'; break;
                    case 'b': replacement = '\b'; break;
                    case 'f': replacement = '\f'; break;
                    case 'n': replacement = '\n'; break;
                    case 'r': replacement = '\r'; break;
                    case 't': replacement = '\t'; break;
                    case 'u': {
                        const std::uint32_t unit = read_hex4();
                        if (unit >= 0xD800u && unit <= 0xDBFFu) {
                            const std::uint32_t low = read_hex4_pair();
                            const std::uint32_t combined =
                                0x10000u + ((unit - 0xD800u) << 10) + (low - 0xDC00u);
                            append_code_point(out, combined);
                        } else if (unit >= 0xDC00u && unit <= 0xDFFFu) {
                            reject(kExitRequestInvalid);  // lone low surrogate
                        } else {
                            append_code_point(out, unit);
                        }
                        continue;
                    }
                    default:
                        reject(kExitRequestInvalid);  // unsupported escape
                }
                out.push_back(replacement);
                continue;
            }
            if (byte < 0x20u) {
                reject(kExitRequestInvalid);  // unescaped control character
            }
            if (byte < 0x80u) {
                out.push_back(static_cast<char>(byte));
                ++position_;
                continue;
            }
            const std::size_t start = position_;
            read_utf8_sequence();
            out.append(input_.substr(start, position_ - start));
        }
        return out;
    }

    std::uint32_t read_hex4() {
        if (position_ + 4 > input_.size()) {
            reject(kExitRequestInvalid);
        }
        std::uint32_t unit = 0;
        for (std::size_t index = 0; index < 4; ++index) {
            const char character = input_[position_ + index];
            std::uint32_t digit = 0;
            if (character >= '0' && character <= '9') {
                digit = static_cast<std::uint32_t>(character - '0');
            } else if (character >= 'a' && character <= 'f') {
                digit = static_cast<std::uint32_t>(character - 'a') + 10u;
            } else if (character >= 'A' && character <= 'F') {
                digit = static_cast<std::uint32_t>(character - 'A') + 10u;
            } else {
                reject(kExitRequestInvalid);
            }
            unit = (unit << 4) | digit;
        }
        position_ += 4;
        return unit;
    }

    std::uint32_t read_hex4_pair() {
        if (input_.compare(position_, 2, "\\u") != 0) {
            reject(kExitRequestInvalid);  // unpaired high surrogate
        }
        position_ += 2;
        const std::uint32_t low = read_hex4();
        if (low < 0xDC00u || low > 0xDFFFu) {
            reject(kExitRequestInvalid);  // unpaired high surrogate
        }
        return low;
    }

    static void append_code_point(std::string& out, std::uint32_t code_point) {
        if (code_point < 0x80u) {
            out.push_back(static_cast<char>(code_point));
        } else if (code_point < 0x800u) {
            out.push_back(static_cast<char>(0xC0u | (code_point >> 6)));
            out.push_back(static_cast<char>(0x80u | (code_point & 0x3Fu)));
        } else if (code_point < 0x10000u) {
            out.push_back(static_cast<char>(0xE0u | (code_point >> 12)));
            out.push_back(static_cast<char>(0x80u | ((code_point >> 6) & 0x3Fu)));
            out.push_back(static_cast<char>(0x80u | (code_point & 0x3Fu)));
        } else {
            out.push_back(static_cast<char>(0xF0u | (code_point >> 18)));
            out.push_back(static_cast<char>(0x80u | ((code_point >> 12) & 0x3Fu)));
            out.push_back(static_cast<char>(0x80u | ((code_point >> 6) & 0x3Fu)));
            out.push_back(static_cast<char>(0x80u | (code_point & 0x3Fu)));
        }
    }

    // Numbers are accepted only in the canonical finite forms the frozen request schema can name:
    // bounded integers and finite decimal reals. NaN/Infinity literals, leading zeros, and
    // non-finite exponents are rejected.
    Value read_number() {
        const std::size_t start = position_;
        if (peek() == '-') {
            ++position_;
        }
        if (at_end()) {
            reject(kExitRequestInvalid);
        }
        if (peek() == '0') {
            ++position_;
            if (!at_end() && peek() >= '0' && peek() <= '9') {
                reject(kExitRequestInvalid);  // leading zero
            }
        } else if (peek() >= '1' && peek() <= '9') {
            while (!at_end() && peek() >= '0' && peek() <= '9') {
                ++position_;
            }
        } else {
            reject(kExitRequestInvalid);
        }
        bool is_real = false;
        if (!at_end() && peek() == '.') {
            is_real = true;
            ++position_;
            std::size_t fraction_digits = 0;
            while (!at_end() && peek() >= '0' && peek() <= '9') {
                ++position_;
                ++fraction_digits;
            }
            if (fraction_digits == 0) {
                reject(kExitRequestInvalid);
            }
        }
        if (!at_end() && (peek() == 'e' || peek() == 'E')) {
            is_real = true;
            ++position_;
            if (!at_end() && (peek() == '+' || peek() == '-')) {
                ++position_;
            }
            std::size_t exponent_digits = 0;
            while (!at_end() && peek() >= '0' && peek() <= '9') {
                ++position_;
                ++exponent_digits;
            }
            if (exponent_digits == 0) {
                reject(kExitRequestInvalid);
            }
        }
        const std::string text = input_.substr(start, position_ - start);
        Value value;
        if (!is_real) {
            errno = 0;
            const long long parsed = std::strtoll(text.c_str(), nullptr, 10);
            if (errno == ERANGE) {
                reject(kExitRequestInvalid);  // integers stay inside int64
            }
            value.kind = Kind::Int;
            value.integer = static_cast<std::int64_t>(parsed);
            return value;
        }
        const double parsed = std::strtod(text.c_str(), nullptr);
        if (!std::isfinite(parsed)) {
            reject(kExitRequestInvalid);  // non-finite number
        }
        value.kind = Kind::Real;
        value.real = parsed;
        return value;
    }

    Value read_array(std::size_t depth) {
        ++position_;  // '['
        Value value;
        value.kind = Kind::Array;
        skip_whitespace();
        if (peek() == ']') {
            ++position_;
            return value;
        }
        while (true) {
            if (value.array.size() >= kMaxCollectionItems) {
                reject(kExitRequestInvalid);
            }
            value.array.push_back(read_value(depth + 1));
            skip_whitespace();
            if (peek() == ',') {
                ++position_;
                skip_whitespace();
                continue;
            }
            if (peek() == ']') {
                ++position_;
                return value;
            }
            reject(kExitRequestInvalid);
        }
    }

    Value read_object(std::size_t depth) {
        ++position_;  // '{'
        Value value;
        value.kind = Kind::Object;
        skip_whitespace();
        if (peek() == '}') {
            ++position_;
            return value;
        }
        while (true) {
            if (value.object.size() >= kMaxCollectionItems) {
                reject(kExitRequestInvalid);
            }
            Member member;
            member.key = read_string();
            skip_whitespace();
            if (peek() != ':') {
                reject(kExitRequestInvalid);
            }
            ++position_;
            skip_whitespace();
            member.value = read_value(depth + 1);
            for (const Member& existing : value.object) {
                if (existing.key == member.key) {
                    reject(kExitRequestInvalid);  // duplicate member
                }
            }
            value.object.push_back(std::move(member));
            skip_whitespace();
            if (peek() == ',') {
                ++position_;
                skip_whitespace();
                continue;
            }
            if (peek() == '}') {
                ++position_;
                return value;
            }
            reject(kExitRequestInvalid);
        }
    }

    std::string input_;
    std::size_t position_ = 0;
};

// ---------------------------------------------------------------------------
// Request accessors
// ---------------------------------------------------------------------------

const Value& member(const Value& object, const char* key) {
    if (object.kind != Kind::Object) {
        reject(kExitRequestInvalid);
    }
    for (const Member& entry : object.object) {
        if (entry.key == key) {
            return entry.value;
        }
    }
    reject(kExitRequestInvalid);  // a closed request always carries this member
}

std::int64_t as_integer(const Value& value) {
    if (value.kind == Kind::Int) {
        return value.integer;
    }
    reject(kExitRequestInvalid);  // bool, real, string, null, and containers are all rejections
}

const std::string& as_string(const Value& value) {
    if (value.kind == Kind::String) {
        return value.string;
    }
    reject(kExitRequestInvalid);
}

double as_number(const Value& value) {
    if (value.kind == Kind::Real) {
        return value.real;
    }
    if (value.kind == Kind::Int) {
        return static_cast<double>(value.integer);
    }
    reject(kExitRequestInvalid);
}

std::vector<double> as_joint_values(const Value& value) {
    if (value.kind != Kind::Array || value.array.size() != teleoperation::JointCount) {
        reject(kExitRequestInvalid);
    }
    std::vector<double> out;
    for (const Value& item : value.array) {
        out.push_back(as_number(item));
    }
    return out;
}

// The one request member the pinned harness declares optional. A JSON null means "no affinity
// preference"; an integer must be a representable logical processor index. Anything else, bool
// included, is a rejection.
std::optional<std::size_t> as_optional_logical_processor(const Value& object, const char* key) {
    const Value* value = nullptr;
    for (const Member& entry : object.object) {
        if (entry.key == key) {
            value = &entry.value;
        }
    }
    if (value == nullptr) {
        reject(kExitRequestInvalid);
    }
    if (value->kind == Kind::Null) {
        return std::nullopt;
    }
    const std::int64_t index = as_integer(*value);
    if (index < 0 || index > kMaxAffinityLogicalProcessor) {
        reject(kExitRequestInvalid);
    }
    return static_cast<std::size_t>(index);
}

// ---------------------------------------------------------------------------
// Total local enum vocabularies
//
// The pinned library exposes no enum-to-string helper for any of its enums, so every spelling the
// frozen result schema can name is mapped here. Each mapping is total: an enumerator the library
// does not declare cannot be produced, and a value outside the declared enumerators is an
// impossible harness fact that invalidates the run.
// ---------------------------------------------------------------------------

const char* outcome_name(teleoperation::RealTimeRunOutcome outcome) {
    switch (outcome) {
        case teleoperation::RealTimeRunOutcome::Completed:
            return "completed";
        case teleoperation::RealTimeRunOutcome::Faulted:
            return "faulted";
        case teleoperation::RealTimeRunOutcome::InvalidRunDuration:
            return "invalid_run_duration";
        case teleoperation::RealTimeRunOutcome::InvalidControllerPeriod:
            return "invalid_controller_period";
        case teleoperation::RealTimeRunOutcome::InvalidLoggerPeriod:
            return "invalid_logger_period";
        case teleoperation::RealTimeRunOutcome::InvalidStartupDelay:
            return "invalid_startup_delay";
        case teleoperation::RealTimeRunOutcome::DeliveryOffsetsOutOfOrder:
            return "delivery_offsets_out_of_order";
        case teleoperation::RealTimeRunOutcome::ControllerTickLimitExceeded:
            return "controller_tick_limit_exceeded";
    }
    reject(kExitHarnessFailure);  // impossible outcome value
}

const char* wait_preference_name(teleoperation::ControllerWaitPreference preference) {
    switch (preference) {
        case teleoperation::ControllerWaitPreference::Automatic:
            return "automatic";
        case teleoperation::ControllerWaitPreference::PortableConditionVariable:
            return "portable_condition_variable";
        case teleoperation::ControllerWaitPreference::WindowsHighResolutionWaitableTimer:
            return "windows_high_resolution_waitable_timer";
    }
    reject(kExitHarnessFailure);  // impossible wait preference value
}

const char* wait_strategy_name(teleoperation::ControllerWaitStrategy strategy) {
    switch (strategy) {
        case teleoperation::ControllerWaitStrategy::PortableConditionVariable:
            return "portable_condition_variable";
        case teleoperation::ControllerWaitStrategy::WindowsHighResolutionWaitableTimer:
            return "windows_high_resolution_waitable_timer";
    }
    reject(kExitHarnessFailure);  // impossible wait strategy value
}

const char* affinity_result_name(teleoperation::ControllerAffinityResult result) {
    switch (result) {
        case teleoperation::ControllerAffinityResult::NotRequested:
            return "not_requested";
        case teleoperation::ControllerAffinityResult::Applied:
            return "applied";
        case teleoperation::ControllerAffinityResult::Unsupported:
            return "unsupported";
        case teleoperation::ControllerAffinityResult::InvalidLogicalProcessor:
            return "invalid_logical_processor";
        case teleoperation::ControllerAffinityResult::ApplicationFailed:
            return "application_failed";
    }
    reject(kExitHarnessFailure);  // impossible affinity result value
}

const char* state_name(teleoperation::InterpolatorState state) {
    switch (state) {
        case teleoperation::InterpolatorState::Buffering:
            return "buffering";
        case teleoperation::InterpolatorState::Running:
            return "running";
        case teleoperation::InterpolatorState::Holding:
            return "holding";
        case teleoperation::InterpolatorState::Faulted:
            return "faulted";
    }
    reject(kExitHarnessFailure);  // impossible state value
}

const char* control_result_name(teleoperation::ControlResult result) {
    switch (result) {
        case teleoperation::ControlResult::Buffering:
            return "buffering";
        case teleoperation::ControlResult::TargetProduced:
            return "target_produced";
        case teleoperation::ControlResult::Holding:
            return "holding";
        case teleoperation::ControlResult::Faulted:
            return "faulted";
    }
    reject(kExitHarnessFailure);  // impossible control result value
}

const char* command_result_name(teleoperation::CommandResult result) {
    switch (result) {
        case teleoperation::CommandResult::Accepted:
            return "accepted";
        case teleoperation::CommandResult::RejectedPositionNotFinite:
            return "rejected_position_not_finite";
        case teleoperation::CommandResult::RejectedPositionOutOfRange:
            return "rejected_position_out_of_range";
        case teleoperation::CommandResult::RejectedDuplicateOrOutOfOrder:
            return "rejected_duplicate_or_out_of_order";
        case teleoperation::CommandResult::RejectedIntervalTooSmall:
            return "rejected_interval_too_small";
        case teleoperation::CommandResult::RejectedExcessiveSenderGap:
            return "rejected_excessive_sender_gap";
        case teleoperation::CommandResult::RejectedBufferFull:
            return "rejected_buffer_full";
    }
    reject(kExitHarnessFailure);  // impossible command result value
}

const char* shutdown_phase_name(teleoperation::ShutdownPhase phase) {
    switch (phase) {
        case teleoperation::ShutdownPhase::Running:
            return "running";
        case teleoperation::ShutdownPhase::StopRequested:
            return "stop_requested";
        case teleoperation::ShutdownPhase::DrainingLogs:
            return "draining_logs";
        case teleoperation::ShutdownPhase::Complete:
            return "complete";
    }
    reject(kExitHarnessFailure);  // impossible shutdown phase value
}

const char* fault_reason_name(teleoperation::FaultReason reason) {
    switch (reason) {
        case teleoperation::FaultReason::None:
            return "none";
        case teleoperation::FaultReason::ExcessiveSenderGap:
            return "excessive_sender_gap";
        case teleoperation::FaultReason::ReceiveTimeout:
            return "receive_timeout";
        case teleoperation::FaultReason::ControllerTimeRegression:
            return "controller_time_regression";
        case teleoperation::FaultReason::ControllerTimeBeforeLatestReceive:
            return "controller_time_before_latest_receive";
        case teleoperation::FaultReason::CommandBufferInconsistent:
            return "command_buffer_inconsistent";
        case teleoperation::FaultReason::InvalidSegmentTiming:
            return "invalid_segment_timing";
        case teleoperation::FaultReason::InvalidStateTransition:
            return "invalid_state_transition";
        case teleoperation::FaultReason::MissingHoldTarget:
            return "missing_hold_target";
        case teleoperation::FaultReason::AdvanceLimitExceeded:
            return "advance_limit_exceeded";
        case teleoperation::FaultReason::DerivativeEstimationFailed:
            return "derivative_estimation_failed";
        case teleoperation::FaultReason::TrajectoryConfigurationFailed:
            return "trajectory_configuration_failed";
        case teleoperation::FaultReason::TrajectoryPositionLimitExceeded:
            return "trajectory_position_limit_exceeded";
        case teleoperation::FaultReason::TrajectoryVelocityLimitExceeded:
            return "trajectory_velocity_limit_exceeded";
        case teleoperation::FaultReason::TrajectoryAccelerationLimitExceeded:
            return "trajectory_acceleration_limit_exceeded";
        case teleoperation::FaultReason::TrajectoryJerkLimitExceeded:
            return "trajectory_jerk_limit_exceeded";
        case teleoperation::FaultReason::TrajectoryEvaluationFailed:
            return "trajectory_evaluation_failed";
    }
    reject(kExitHarnessFailure);  // impossible fault reason value
}

// The pinned sample carries no sequence member, so the bridge emits the deterministic zero-based
// position in the harness drain order, which is the vector order. The caller bounds the vector
// length before rendering, so the emitted sequence stays inside the frozen 0..2047 sample range.
std::int64_t drain_sequence(const std::size_t index) {
    return static_cast<std::int64_t>(index);
}

// The pinned sample reports "no failure" with one past the last index of that domain, which is
// also the frozen schema maximum. Anything larger is an impossible harness fact.
std::int64_t failed_index(const std::size_t value, const std::size_t none_sentinel) {
    if (value > none_sentinel) {
        reject(kExitHarnessFailure);
    }
    return static_cast<std::int64_t>(value);
}

// The frozen result schema permits the two trajectory failure numbers only for a trajectory fault
// reason, so the mapping from the pinned enum must be total over exactly that set.
bool is_trajectory_reason(const teleoperation::FaultReason reason) {
    switch (reason) {
        case teleoperation::FaultReason::TrajectoryConfigurationFailed:
        case teleoperation::FaultReason::TrajectoryPositionLimitExceeded:
        case teleoperation::FaultReason::TrajectoryVelocityLimitExceeded:
        case teleoperation::FaultReason::TrajectoryAccelerationLimitExceeded:
        case teleoperation::FaultReason::TrajectoryJerkLimitExceeded:
        case teleoperation::FaultReason::TrajectoryEvaluationFailed:
            return true;
        default:
            return false;
    }
}

// A duration the pinned harness reports must be a non-negative count the contract can name. A
// negative or out-of-range duration is an impossible harness fact, never a clamped value.
std::int64_t duration_ns(const std::chrono::nanoseconds duration) {
    const std::int64_t count = duration.count();
    if (count < 0 || count > kMaxControllerTimeNs) {
        reject(kExitHarnessFailure);
    }
    return count;
}

std::int64_t counter_value(const std::size_t value) {
    if (value > static_cast<std::size_t>(std::numeric_limits<std::int64_t>::max())) {
        reject(kExitHarnessFailure);
    }
    return static_cast<std::int64_t>(value);
}

// ---------------------------------------------------------------------------
// Strict bounded JSON writer (deterministic: frozen member order, compact separators)
// ---------------------------------------------------------------------------

void write_escaped(std::string& out, const std::string& text) {
    out.push_back('"');
    for (const char raw : text) {
        const auto byte = static_cast<unsigned char>(raw);
        switch (byte) {
            case '"': out += "\\\""; break;
            case '\\': out += "\\\\"; break;
            case '\b': out += "\\b"; break;
            case '\f': out += "\\f"; break;
            case '\n': out += "\\n"; break;
            case '\r': out += "\\r"; break;
            case '\t': out += "\\t"; break;
            default:
                if (byte < 0x20u) {
                    char buffer[7];
                    std::snprintf(buffer, sizeof(buffer), "\\u%04x", byte);
                    out += buffer;
                } else {
                    out.push_back(raw);  // validated UTF-8 passes through unescaped
                }
        }
    }
    out.push_back('"');
}

void write_double(std::string& out, double value) {
    if (!std::isfinite(value)) {
        reject(kExitHarnessFailure);  // a non-finite harness fact invalidates the run
    }
    char buffer[40];
    int precision = 17;
    for (; precision >= 1; --precision) {
        const int length = std::snprintf(buffer, sizeof(buffer), "%.*g", precision, value);
        if (length > 0 && std::strtod(buffer, nullptr) == value) {
            break;
        }
    }
    if (precision < 1 || !std::isfinite(std::strtod(buffer, nullptr))) {
        reject(kExitHarnessFailure);
    }
    out += buffer;
}

struct Sink {
    std::string buffer;
    bool pending = false;

    // A completed value sets pending; the next member key or array element emits exactly one comma
    // before it. Entering a container clears pending; closing one re-arms it unless the container
    // was the final member of its parent.
    void key(const char* name) {
        if (pending) {
            buffer.push_back(',');
        }
        pending = false;
        write_escaped(buffer, name);
        buffer.push_back(':');
    }
};

void write_string(Sink& sink, const char* key, const std::string& value) {
    sink.key(key);
    write_escaped(sink.buffer, value);
    sink.pending = true;
}

void write_int(Sink& sink, const char* key, std::int64_t value) {
    sink.key(key);
    sink.buffer += std::to_string(value);
    sink.pending = true;
}

void write_bool(Sink& sink, const char* key, bool value) {
    sink.key(key);
    sink.buffer += value ? "true" : "false";
    sink.pending = true;
}

void write_number(Sink& sink, const char* key, double value) {
    sink.key(key);
    write_double(sink.buffer, value);
    sink.pending = true;
}

void write_null(Sink& sink, const char* key) {
    sink.key(key);
    sink.buffer += "null";
    sink.pending = true;
}

// The pinned run result reports the affinity request as an optional index. A missing preference is
// JSON null; a reported index must still be one the contract can name.
void write_optional_logical_processor(Sink& sink, const char* key,
                                      const std::optional<std::size_t>& value) {
    if (!value.has_value()) {
        write_null(sink, key);
        return;
    }
    if (*value > static_cast<std::size_t>(kMaxAffinityLogicalProcessor)) {
        reject(kExitHarnessFailure);  // an unrepresentable index is an impossible harness fact
    }
    write_int(sink, key, static_cast<std::int64_t>(*value));
}

void begin_object(Sink& sink, const char* key) {
    if (key != nullptr) {
        sink.key(key);
    }
    if (sink.pending) {  // array element separator
        sink.buffer.push_back(',');
    }
    sink.pending = false;
    sink.buffer.push_back('{');
}

void end_object(Sink& sink, const bool last) {
    sink.buffer.push_back('}');
    sink.pending = !last;
}

void begin_array(Sink& sink, const char* key) {
    if (key != nullptr) {
        sink.key(key);
    }
    sink.pending = false;
    sink.buffer.push_back('[');
}

void end_array(Sink& sink, const bool last) {
    sink.buffer.push_back(']');
    sink.pending = !last;
}

void write_instant(Sink& sink, const char* key, const char* domain, std::int64_t ns, bool last) {
    begin_object(sink, key);
    write_string(sink, "domain", domain);
    write_int(sink, "ns", ns);
    end_object(sink, last);
}

void write_joint_values(Sink& sink, const char* key, const teleoperation::JointPositions& values,
                        bool last) {
    begin_array(sink, key);
    for (std::size_t index = 0; index < values.size(); ++index) {
        write_double(sink.buffer, values[index]);
        if (index + 1 < values.size()) {
            sink.buffer.push_back(',');
        }
    }
    end_array(sink, last);
}

// ---------------------------------------------------------------------------
// Child document emission
// ---------------------------------------------------------------------------

std::string render_child_document(const teleoperation::RealTimeRunResult& result) {
    // The pinned run result carries no capture-complete member: capture is complete exactly when
    // the harness dropped no telemetry on that stream.
    const bool input_complete = result.dropped_input_telemetry_count == 0;
    const bool control_complete = result.dropped_control_telemetry_count == 0;
    Sink sink;
    begin_object(sink, nullptr);
    write_string(sink, "contract_version", "tci-rt-child/1");
    sink.key("run");
    begin_object(sink, nullptr);
    write_string(sink, "outcome", outcome_name(result.outcome));
    write_string(sink, "final_state", state_name(result.final_state));
    write_string(sink, "fault_reason", fault_reason_name(result.fault_reason));
    write_string(sink, "shutdown_phase", shutdown_phase_name(result.shutdown_phase));
    write_int(sink, "configured_run_duration_ns", duration_ns(result.configured_run_duration));
    write_int(sink, "configured_controller_period_ns",
              duration_ns(result.configured_controller_period));
    write_int(sink, "configured_logger_poll_period_ns",
              duration_ns(result.configured_logger_poll_period));
    write_int(sink, "configured_startup_delay_ns", duration_ns(result.configured_startup_delay));
    write_string(sink, "configured_wait_preference",
                 wait_preference_name(result.configured_controller_wait_preference));
    write_string(sink, "controller_wait_strategy",
                 wait_strategy_name(result.controller_wait_strategy));
    write_optional_logical_processor(sink, "requested_controller_logical_processor",
                                     result.requested_controller_logical_processor);
    write_string(sink, "controller_affinity_result",
                 affinity_result_name(result.controller_affinity_result));
    write_int(sink, "scheduled_command_count", counter_value(result.scheduled_command_count));
    write_int(sink, "delivered_command_count", counter_value(result.delivered_command_count));
    write_int(sink, "controller_tick_count", counter_value(result.controller_tick_count));
    write_int(sink, "skipped_controller_period_count",
              counter_value(result.skipped_controller_period_count));
    write_int(sink, "p50_controller_lateness_ns", duration_ns(result.p50_controller_lateness));
    write_int(sink, "p95_controller_lateness_ns", duration_ns(result.p95_controller_lateness));
    write_int(sink, "p99_controller_lateness_ns", duration_ns(result.p99_controller_lateness));
    write_int(sink, "maximum_controller_lateness_ns",
              duration_ns(result.maximum_controller_lateness));
    write_int(sink, "maximum_control_call_duration_ns",
              duration_ns(result.maximum_control_call_duration));
    write_int(sink, "wall_time_ns", duration_ns(result.wall_time));
    write_int(sink, "dropped_input_telemetry_count",
              counter_value(result.dropped_input_telemetry_count));
    write_int(sink, "dropped_control_telemetry_count",
              counter_value(result.dropped_control_telemetry_count));
    end_object(sink, false);
    sink.key("evidence");
    begin_object(sink, nullptr);
    sink.key("capture");
    begin_object(sink, nullptr);
    write_bool(sink, "input_complete", input_complete);
    write_bool(sink, "control_complete", control_complete);
    end_object(sink, false);
    begin_array(sink, "input_telemetry");
    for (std::size_t index = 0; index < result.input_telemetry.size(); ++index) {
        const teleoperation::InputTelemetrySample& sample = result.input_telemetry[index];
        begin_object(sink, nullptr);
        write_int(sink, "sequence", drain_sequence(index));
        write_instant(sink, "received_time", "controller",
                      sample.received_time.nanoseconds_since_controller_epoch, false);
        write_instant(sink, "sender_time", "sender",
                      sample.sender_time.nanoseconds_since_sender_epoch, false);
        write_joint_values(sink, "commanded_positions", sample.commanded_positions, false);
        write_string(sink, "result", command_result_name(sample.result));
        end_object(sink, index + 1 == result.input_telemetry.size());
    }
    end_array(sink, false);
    begin_array(sink, "control_telemetry");
    for (std::size_t index = 0; index < result.control_telemetry.size(); ++index) {
        const teleoperation::ControlTelemetrySample& sample = result.control_telemetry[index];
        begin_object(sink, nullptr);
        write_int(sink, "sequence", drain_sequence(index));
        write_instant(sink, "controller_time", "controller",
                      sample.controller_time.nanoseconds_since_controller_epoch, false);
        write_joint_values(sink, "target_positions", sample.target_positions, false);
        write_int(sink, "segment_elapsed_ns", sample.segment_elapsed_nanoseconds);
        write_int(sink, "segment_duration_ns", sample.segment_duration_nanoseconds);
        write_string(sink, "result", control_result_name(sample.result));
        write_string(sink, "state", state_name(sample.state));
        write_string(sink, "fault_reason", fault_reason_name(sample.fault_reason));
        write_int(sink, "failed_command",
                  failed_index(sample.failed_command,
                               teleoperation::ControlTelemetrySample::NoFailedCommand));
        write_int(sink, "failed_joint",
                  failed_index(sample.failed_joint,
                               teleoperation::ControlTelemetrySample::NoFailedJoint));
        write_bool(sink, "has_target", sample.has_target);
        // The pinned sample always carries both trajectory numbers. They are evidence only for a
        // trajectory fault reason; every other reason must emit JSON null.
        if (is_trajectory_reason(sample.fault_reason)) {
            write_number(sink, "trajectory_failure_time_seconds",
                         sample.trajectory_failure_time_seconds);
            write_number(sink, "trajectory_failure_value", sample.trajectory_failure_value);
        } else {
            write_null(sink, "trajectory_failure_time_seconds");
            write_null(sink, "trajectory_failure_value");
        }
        end_object(sink, index + 1 == result.control_telemetry.size());
    }
    end_array(sink, false);
    begin_array(sink, "controller_timing");
    for (std::size_t index = 0; index < result.controller_timing.size(); ++index) {
        const teleoperation::ControllerTimingSample& sample = result.controller_timing[index];
        begin_object(sink, nullptr);
        write_int(sink, "sequence", drain_sequence(index));
        write_int(sink, "scheduled_offset_ns", duration_ns(sample.scheduled_offset));
        write_int(sink, "actual_start_offset_ns", duration_ns(sample.actual_start_offset));
        write_int(sink, "lateness_ns", duration_ns(sample.lateness));
        write_int(sink, "update_duration_ns", duration_ns(sample.update_duration));
        end_object(sink, index + 1 == result.controller_timing.size());
    }
    end_array(sink, true);
    end_object(sink, true);  // evidence
    end_object(sink, true);  // root
    sink.buffer.push_back('\n');
    return sink.buffer;
}

// ---------------------------------------------------------------------------
// Request -> harness scenario
// ---------------------------------------------------------------------------

// Checked nanosecond addition: a negative addend or a sum past the frozen contract ceiling is a
// request rejection, never a wraparound.
std::int64_t checked_add_ns(const std::int64_t base, const std::int64_t addend) {
    if (addend < 0 || base < 0 || base > kMaxControllerTimeNs || addend > kMaxControllerTimeNs) {
        reject(kExitRequestInvalid);
    }
    return base + addend;
}

std::int64_t checked_configuration_sum(const std::int64_t base, const std::int64_t margin) {
    if (base < 0 || margin <= 0 || base > kMaxConfigurationSumNs - margin) {
        reject(kExitRequestInvalid);
    }
    return base + margin;
}

// The frozen request carries the two ordering margins separately; the pinned configuration owns the
// two derived ceilings. The pinned validity predicate then judges the ordering those ceilings
// actually represent.
teleoperation::InterpolatorConfiguration build_configuration(const Value& request) {
    const Value& interpolator = member(member(request, "scenario"), "interpolator");
    const Value& configuration = member(interpolator, "configuration");
    const std::int64_t minimum_message_interval =
        as_integer(member(configuration, "minimum_message_interval_ns"));
    const std::int64_t sender_interval_margin =
        as_integer(member(configuration, "sender_interval_margin_ns"));
    const std::int64_t hold_timeout = as_integer(member(configuration, "hold_timeout_ns"));
    const std::int64_t fault_timeout_margin =
        as_integer(member(configuration, "fault_timeout_margin_ns"));

    teleoperation::InterpolatorConfiguration out;
    out.minimum_message_interval = std::chrono::nanoseconds(minimum_message_interval);
    out.maximum_sender_interval = std::chrono::nanoseconds(
        checked_configuration_sum(minimum_message_interval, sender_interval_margin));
    out.hold_timeout = std::chrono::nanoseconds(hold_timeout);
    out.fault_timeout =
        std::chrono::nanoseconds(checked_configuration_sum(hold_timeout, fault_timeout_margin));
    if (!out.isValid()) {
        reject(kExitRequestInvalid);
    }
    return out;
}

// The pinned JointLimit takes eight doubles in minimum/maximum order for position, velocity,
// acceleration, and jerk.
teleoperation::JointLimit build_joint_limit(const Value& joint) {
    const double minimum_position = as_number(member(member(joint, "position"), "minimum"));
    const double maximum_position = as_number(member(member(joint, "position"), "maximum"));
    const double minimum_velocity = as_number(member(member(joint, "velocity"), "minimum"));
    const double maximum_velocity = as_number(member(member(joint, "velocity"), "maximum"));
    const double minimum_acceleration =
        as_number(member(member(joint, "acceleration"), "minimum"));
    const double maximum_acceleration =
        as_number(member(member(joint, "acceleration"), "maximum"));
    const double minimum_jerk = as_number(member(member(joint, "jerk"), "minimum"));
    const double maximum_jerk = as_number(member(member(joint, "jerk"), "maximum"));
    if (minimum_position > maximum_position || minimum_velocity > maximum_velocity ||
        minimum_acceleration > maximum_acceleration || minimum_jerk > maximum_jerk) {
        reject(kExitRequestInvalid);  // frozen request rule: ordered limits
    }
    return teleoperation::JointLimit(minimum_position, maximum_position, minimum_velocity,
                                     maximum_velocity, minimum_acceleration, maximum_acceleration,
                                     minimum_jerk, maximum_jerk);
}

teleoperation::JointLimits build_joint_limits(const Value& request) {
    const Value& interpolator = member(member(request, "scenario"), "interpolator");
    const Value& limits = member(interpolator, "joint_limits");
    if (limits.kind != Kind::Array || limits.array.size() != teleoperation::JointCount) {
        reject(kExitRequestInvalid);
    }
    // A braced-init-list evaluates its elements in order, so the six limits keep request order.
    return teleoperation::JointLimits{build_joint_limit(limits.array[0]),
                                      build_joint_limit(limits.array[1]),
                                      build_joint_limit(limits.array[2]),
                                      build_joint_limit(limits.array[3]),
                                      build_joint_limit(limits.array[4]),
                                      build_joint_limit(limits.array[5])};
}

teleoperation::ControllerWaitPreference build_wait_preference(const Value& scenario) {
    const std::string& name = as_string(member(scenario, "wait_strategy"));
    if (name == "automatic") {
        return teleoperation::ControllerWaitPreference::Automatic;
    }
    if (name == "portable_condition_variable") {
        return teleoperation::ControllerWaitPreference::PortableConditionVariable;
    }
    if (name == "windows_high_resolution_waitable_timer") {
        return teleoperation::ControllerWaitPreference::WindowsHighResolutionWaitableTimer;
    }
    reject(kExitRequestInvalid);  // an unsupported strategy is never coerced to automatic
}

// The pinned scenario schedules each command by an offset from the run start, so the request
// carries those offsets directly. They must be non-decreasing and inside the frozen ceiling: the
// pinned harness reports an out-of-order schedule as its own outcome, and the contract rejects it
// before the run starts. An offset past the run duration stays representable, because a command
// the run never reaches is a scheduled-but-undelivered observation, not a malformed request.
std::vector<teleoperation::RealTimeScheduledCommand> build_commands(const Value& request) {
    const Value& commands = member(member(request, "scenario"), "commands");
    if (commands.kind != Kind::Array || commands.array.empty() ||
        commands.array.size() > kMaxCollectionItems) {
        reject(kExitRequestInvalid);
    }
    std::vector<teleoperation::RealTimeScheduledCommand> out;
    std::int64_t previous_offset_ns = 0;
    for (const Value& command : commands.array) {
        if (as_string(member(command, "unit")) != "nanoseconds") {
            reject(kExitRequestInvalid);
        }
        const std::int64_t offset_ns = as_integer(member(command, "delivery_offset_ns"));
        if (offset_ns < previous_offset_ns || offset_ns > kMaxDurationNs) {
            reject(kExitRequestInvalid);  // non-monotonic or oversized schedule
        }
        previous_offset_ns = offset_ns;
        teleoperation::RealTimeScheduledCommand scheduled;
        scheduled.delivery_offset = std::chrono::nanoseconds(offset_ns);
        scheduled.command.sender_time.nanoseconds_since_sender_epoch =
            as_integer(member(command, "sender_time_ns"));
        const std::vector<double> positions = as_joint_values(member(command, "joint_positions"));
        for (std::size_t index = 0; index < teleoperation::JointCount; ++index) {
            scheduled.command.positions[index] = positions[index];
        }
        out.push_back(scheduled);
    }
    return out;
}

// ---------------------------------------------------------------------------
// Entry point
// ---------------------------------------------------------------------------

std::string read_stdin_bounded() {
    std::string data;
    char buffer[65536];
    while (true) {
        const std::size_t read = std::fread(buffer, 1, sizeof(buffer), stdin);
        data.append(buffer, read);
        if (read < sizeof(buffer)) {
            break;
        }
        if (data.size() > kMaxStdinBytes) {
            reject(kExitRequestInvalid);  // oversized request
        }
    }
    if (data.size() > kMaxStdinBytes) {
        reject(kExitRequestInvalid);
    }
    return data;
}

int run() {
    const std::string input = read_stdin_bounded();
    Reader reader(input);
    const Value request = reader.read_document();

    // The compiled-in identity is the only identity this binary can attest to. A request that
    // selects another profile, or that names the compiled-in profile while carrying a foreign
    // source commit, is rejected before the harness is constructed.
    if (as_string(member(request, "target_id")) != kProfileId ||
        as_string(member(member(request, "target"), "commit")) != kSourceCommit) {
        reject(kExitRequestInvalid);
    }

    const Value& scenario = member(request, "scenario");
    const std::int64_t run_duration_ns = as_integer(member(scenario, "run_duration_ns"));
    const std::int64_t controller_period_ns = as_integer(member(scenario, "controller_period_ns"));
    const std::int64_t logger_poll_period_ns =
        as_integer(member(scenario, "logger_poll_period_ns"));
    const std::int64_t startup_delay_ns = as_integer(member(scenario, "startup_delay_ns"));
    const std::int64_t maximum_controller_ticks =
        as_integer(member(scenario, "maximum_controller_ticks"));
    if (run_duration_ns <= 0 || controller_period_ns <= 0 || logger_poll_period_ns <= 0 ||
        startup_delay_ns < 0 || maximum_controller_ticks <= 0 ||
        static_cast<std::uint64_t>(maximum_controller_ticks) > kMaxControllerTicks ||
        checked_add_ns(startup_delay_ns, run_duration_ns) > kMaxDurationNs) {
        reject(kExitRequestInvalid);
    }

    // The pinned harness is configured once through its constructor and exposes exactly one
    // scenario-running entry point. It is the only TCI API this bridge calls.
    const teleoperation::JointLimits joint_limits = build_joint_limits(request);
    const teleoperation::InterpolatorConfiguration configuration = build_configuration(request);
    const teleoperation::RealTimeHarness harness(joint_limits, configuration);

    teleoperation::RealTimeScenario built;
    built.run_duration = std::chrono::nanoseconds(run_duration_ns);
    built.controller_period = std::chrono::nanoseconds(controller_period_ns);
    built.logger_poll_period = std::chrono::nanoseconds(logger_poll_period_ns);
    built.startup_delay = std::chrono::nanoseconds(startup_delay_ns);
    built.maximum_controller_ticks = static_cast<std::size_t>(maximum_controller_ticks);
    built.controller_wait_preference = build_wait_preference(scenario);
    built.controller_logical_processor =
        as_optional_logical_processor(scenario, "controller_logical_processor");
    built.commands = build_commands(request);

    const teleoperation::RealTimeRunResult result = harness.run(built);

    if (result.input_telemetry.size() > kMaxTelemetrySamples ||
        result.control_telemetry.size() > kMaxTelemetrySamples ||
        result.controller_timing.size() > kMaxTelemetrySamples) {
        reject(kExitHarnessFailure);
    }
    const std::string document = render_child_document(result);
    if (document.size() > kMaxStdoutBytes) {
        reject(kExitOutputLimit);
    }
    std::fwrite(document.data(), 1, document.size(), stdout);
    std::fflush(stdout);
    return kExitOk;
}

}  // namespace

int main() {
    try {
        return run();
    } catch (const Rejection& rejection) {
        std::fflush(stdout);
        return rejection.code;
    } catch (...) {
        std::fflush(stdout);
        return kExitInternal;
    }
}
