# Security policy

## Reporting a vulnerability

Please report security-sensitive issues privately through GitHub Security
Advisories rather than opening a public issue. A private contact route is also
available through <https://www.mark-strachan.com>. Include the affected
revision, reproduction steps, expected impact, and any evidence artifacts that
can be shared safely.

Do not include API keys, model credentials, private source code, proprietary prompts, personal information, or unrestricted execution artifacts in a report.

## Security boundary

ATS is designed to execute bounded registered scenarios and consume untrusted
model output. Version 1.0.0 implements closed schema validation, deterministic
resource budgets, append-only evidence, replay integrity checks,
non-authoritative model programs, registered TCI admission, and constrained
target-specific process adapters.

Version 1.0.0 is not a general code-execution sandbox, vulnerability scanner,
network testing service, robot controller, or hardware safety system. Provider
transport can contact an explicitly configured model endpoint, and fixed TCI
adapters can launch only their reviewed local target under the documented host
policy. Model output remains untrusted proposal data and cannot determine a
mechanical oracle result, safety classification, execution admission, patch
acceptance, or finding acceptance.
