"""Create and verify the sanitized ATS public source export."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import tarfile
import tempfile
import unicodedata
from pathlib import Path
from urllib.parse import unquote, urlsplit

EXCLUDED_PREFIXES = (
    "docs/agent-work/",
    "docs/INTERNAL_RELEASE_REVIEW_CHECKLIST.md",
    "docs/RELEASE_CONTROL_MANIFEST.md",
    "SECURITY_CONTEXT.md",
    "docs/operations/SECURITY_SENSITIVE_OPERATION_LOG.md",
    "config/executors.json",
    "docs/architecture/portfolio-context.md",
    "docs/ATS_ARCHITECTURE_V1.md",
    "docs/ImplementationCheckpoint.md",
    "docs/design/IntelligentAdversarialTestingDesign.md",
    "docs/design/exports/IntelligentAdversarialTestingDesign.html",
    "docs/design/exports/IntelligentAdversarialTestingDesign.pdf",
)

PUBLIC_TCI_CONFIG = frozenset({"config/tci/v1.0.0.json", "config/tci/v1.0.1-candidate.json"})
PDF_PROVENANCE = "output/pdf/public-pdf-provenance.json"
WHITEPAPER_SOURCE = "docs/whitepapers/ATS_TCI_WHITEPAPER.md"
WHITEPAPER_PDF = "output/pdf/ats-tci-whitepaper.pdf"
SYNTHESIS_SOURCE = "docs/whitepapers/EVIDENCE_FIRST_TELEOPERATION_CASE_STUDY.md"
SYNTHESIS_PDF = "output/pdf/evidence-first-teleoperation-case-study.pdf"
PERFORMANCE_SOURCE = "docs/whitepapers/TCI_PERFORMANCE_AND_RELIABILITY_REPORT.md"
PERFORMANCE_PDF = "output/pdf/tci-performance-and-reliability.pdf"
PUBLICATION_INDEX_SOURCE = "docs/PUBLICATION_INDEX.md"
PUBLICATION_INDEX_PDF = "output/pdf/publication-index.pdf"
DESIGN_PDF = "docs/design/exports/AdversarialTestingSystemDesign.pdf"
PUBLIC_PDF_SOURCES = {
    WHITEPAPER_PDF: WHITEPAPER_SOURCE,
    SYNTHESIS_PDF: SYNTHESIS_SOURCE,
    PERFORMANCE_PDF: PERFORMANCE_SOURCE,
    PUBLICATION_INDEX_PDF: PUBLICATION_INDEX_SOURCE,
}
CONFIG_EXTENSIONS = {".cfg", ".ini", ".json", ".toml", ".yaml", ".yml"}
ROUTING_FIELDS = re.compile(
    r"""(?im)(?:^|[{,\s])["']?(executor_root|knowledge_root|transport_ref|credential_ref|trust_zone)["']?\s*[:=]"""
)
PRIVATE_PATTERNS = (
    re.compile(r"[A-Za-z]:[\\/]+Users[\\/]", re.IGNORECASE),
    re.compile(r"(?:^|[\\/])AppData(?:[\\/]|$)", re.IGNORECASE),
    re.compile(r"(?:^|[\\/])\.codex(?:[\\/]|$)", re.IGNORECASE),
    re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b"),
    re.compile(
        r"\blocal[/\\](?:dispatch|collections|verification|attempts|reviews)[/\\]", re.IGNORECASE
    ),
    # Detect operational notes independently of their directory, name, or file extension.
    re.compile(
        r"(?im)^[ \t]*(?:[-*|][ \t]*)?[*\x60]*"
        r"(?:managed[-_ ]+(?:checkout|worktree|repo(?:sitory)?[-_ ]+path)(?:[-_ ]+(?:path|root))?"
        r"|agent[-_ ]+canvas[-_ ]+root|executor[-_ ]+(?:routing|profile[-_ ]+mapping))"
        r"[*\x60]*[ \t]*[:=|][ \t]*\S"
    ),
    re.compile(
        r"(?i)\x60[^\r\n\x60]+\x60[ \t]+binds[ \t]+(?:the[ \t]+)?[^\r\n.]{1,100}\bprofile\b"
    ),
    re.compile(
        r"(?i)\bprivate[ \t]+tailscale\b|\b(?:mounted|managed)[ \t]+by[ \t]+agent[ \t]+canvas\b"
        r"|(?m:^[ \t]*(?:[-*|][ \t]*)?[*\x60]*"
        r"(?:executor[-_ ]+host|host[-_ ]+address|network[-_ ]+endpoint)"
        r"[*\x60]*[ \t]*[:=|][ \t]*\S)"
    ),
)

MARKDOWN_LINK = re.compile(r"(?<!!)\[[^\]]*\]\(([^)]+)\)")
MARKDOWN_REF = re.compile(r"(?m)^ {0,3}\[[^\]\n]+\]:[ \t]*(<[^>\n]+>|\S+)")
MARKDOWN_FENCE = re.compile(r"(?ms)^ {0,3}(\x60{3,}|~{3,})[^\r\n]*\n.*?^ {0,3}\1[ \t]*$")

CLAIM_EVIDENCE = {
    "TCI-RECOVERY-001": (
        "TASK-054/055",
        "TASK-054-r1/burst-recovery-001/launches.json",
        "TASK-055-r1/recovery-latency-001/launches.json",
    ),
    "TCI-JITTER-001": (
        "TASK-056",
        "TASK-056-r1/delivery-jitter-001/target-outcomes.json",
        "DERIVED/corrected-jitter-task056-r1.json",
    ),
}

# These files deliberately exercise redaction and hostile-input handling with
# synthetic credentials and host paths. A content hash binds each exception so
# an unrelated edit cannot silently inherit it.
SYNTHETIC_FIXTURE_HASHES = {
    "tests/model/test_local_provider.py": (
        "532b645f229cd45033bbf83a3cbfdf37d98c41ea9235e82e406089a95c71ba1c"
    ),
    "tests/regression/test_m3b_run.py": (
        "90b9b7eb4c457ad3f43c469f7f0f71900b8d38dfe106719035e108f480b8de3f"
    ),
    "tests/schema/test_validation.py": (
        "f97501f6aabf60c983473da154e096c2680e759ee6675cdd01639b46ab251096"
    ),
    "tests/tci/test_real_time_process.py": (
        "d769936620e8bd6ecf227070c2dc4e249ad19a1333a80011b96cbe44ffd4d6ab"
    ),
    "tests/tci/test_windows_native.py": (
        "15b3c2ed7948ab2f7bd70c4c1bd58b0c5330cb1ffffc73df2c41d6e2435bb360"
    ),
}


def _git(root: Path, *arguments: str) -> str:
    completed = subprocess.run(
        ["git", *arguments],
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
    )
    return completed.stdout.strip()


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _scan_text(path: Path) -> list[str]:
    data = path.read_bytes()
    if b"\x00" in data:
        return []
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return []
    return [pattern.pattern for pattern in PRIVATE_PATTERNS if pattern.search(text)]


def _private_configuration(relative: str, path: Path) -> bool:
    name = relative.casefold()
    if name.startswith("config/") and name not in PUBLIC_TCI_CONFIG:
        return True
    if path.suffix.lower() not in CONFIG_EXTENSIONS:
        return False
    if re.search(
        r"(?:^|/)(?:executors?|executor[-_]routing|provider[-_]routing)(?:[./_-]|$)", name
    ):
        return True
    fields = set(ROUTING_FIELDS.findall(path.read_text(encoding="utf-8").casefold()))
    return "executor_root" in fields or (
        bool(fields & {"knowledge_root", "trust_zone", "transport_ref"})
        and "credential_ref" in fields
    )


def _markdown_anchors(text: str) -> set[str]:
    anchors = set(re.findall(r"""(?i)\b(?:name|id)=["']([^"']+)["']""", text))
    seen: dict[str, int] = {}
    for title in re.findall(r"(?m)^ {0,3}#{1,6}[ \t]+([^\n]+)", text):
        slug = "".join(
            char
            for char in title.rstrip(" #").lower()
            if char in " _-" or unicodedata.category(char)[0] in "LMN"
        ).replace(" ", "-")
        index = seen.get(slug, 0)
        seen[slug] = index + 1
        anchors.add(f"{slug}-{index}" if index else slug)
    return anchors


def _check_markdown_links(root: Path) -> int:
    checked = 0
    missing: list[str] = []
    documents = {
        document.resolve(): MARKDOWN_FENCE.sub("", document.read_text(encoding="utf-8"))
        for document in sorted(root.rglob("*.md"))
    }
    anchors = {document: _markdown_anchors(text) for document, text in documents.items()}
    for document, text in documents.items():
        for raw_target in MARKDOWN_LINK.findall(text) + MARKDOWN_REF.findall(text):
            target = raw_target.strip().split(" ", 1)[0].strip("<>")
            if not target or target.startswith(("http://", "https://", "mailto:")):
                continue
            checked += 1
            link = urlsplit(target)
            relative_path = unquote(link.path)
            candidate = (document.parent / relative_path).resolve() if relative_path else document
            if (
                link.scheme
                or link.netloc
                or Path(relative_path).is_absolute()
                or not candidate.is_relative_to(root)
                or not candidate.exists()
                or (
                    link.fragment
                    and candidate in anchors
                    and unquote(link.fragment) not in anchors[candidate]
                )
            ):
                missing.append(document.relative_to(root).as_posix())
    if missing:
        raise RuntimeError("export link check failed: " + ", ".join(sorted(set(missing))))
    return checked


def _check_claim_provenance(root: Path) -> None:
    crosswalk = (root / "docs/EVIDENCE_TO_CLAIM_CROSSWALK.md").read_text(encoding="utf-8")
    for claim_id, (task, *evidence) in CLAIM_EVIDENCE.items():
        rows = [
            line for line in crosswalk.splitlines() if line.startswith(f"| \x60{claim_id}\x60 |")
        ]
        citations = {f"../studies/tci/performance/evidence/{name}" for name in evidence}
        if (
            len(rows) != 1
            or task not in rows[0]
            or set(MARKDOWN_LINK.findall(rows[0])) != citations
        ):
            raise RuntimeError(f"claim evidence mismatch: {claim_id}")


def _check_pdf_provenance(root: Path) -> None:
    records = json.loads((root / PDF_PROVENANCE).read_bytes())
    manifest_path = root / "docs/PDF_LINK_BINDING_MANIFEST.json"
    manifest_record = json.loads(manifest_path.read_bytes())
    manifest_entries = [
        *manifest_record.get("documents", []),
        *manifest_record.get("repositories", []),
    ]
    manifest_fully_bound = bool(manifest_entries) and all(
        isinstance(item, dict) and item.get("public_url") is not None
        for item in manifest_entries
    )
    expected = {DESIGN_PDF, *PUBLIC_PDF_SOURCES, *PUBLIC_PDF_SOURCES.values()}
    expected_pdfs = {DESIGN_PDF, *PUBLIC_PDF_SOURCES}
    pdfs = {path.relative_to(root).as_posix() for path in root.rglob("*.pdf")}
    provenance_format = records.get("format")
    file_records = records.get("files", {})
    if provenance_format == "ats-public-pdf-provenance/1":
        file_hashes = file_records
    elif provenance_format == "ats-public-pdf-provenance/2" and isinstance(file_records, dict):
        file_hashes = {
            path: value.get("sha256") if isinstance(value, dict) else None
            for path, value in file_records.items()
        }
    else:
        file_hashes = {}
    base_invalid = (
        pdfs != expected_pdfs
        or provenance_format not in {
            "ats-public-pdf-provenance/1",
            "ats-public-pdf-provenance/2",
        }
        or (
            manifest_record.get("format") == "ats-public-pdf-link-bindings/2"
            and manifest_fully_bound
            and provenance_format != "ats-public-pdf-provenance/2"
        )
        or set(file_records) != expected
        or any(_sha256(root / path) != file_hashes.get(path) for path in expected)
    )
    release_invalid = False
    if provenance_format == "ats-public-pdf-provenance/2":
        release = records.get("release")
        manifest = manifest_path
        renderer = root / "tools/build_tci_whitepaper_pdf.py"
        documents = release.get("documents") if isinstance(release, dict) else None
        manifest_documents = manifest_record.get("documents", [])
        manifest_repositories = manifest_record.get("repositories", [])
        expected_bindings = {
            item["id"]: item["public_url"]
            for item in [*manifest_documents, *manifest_repositories]
            if isinstance(item, dict) and item.get("public_url") is not None
        }
        expected_documents = {
            item["id"]: {
                "asset": item["asset"],
                "pdf": item["pdf"],
                "repository": f"{item['owner']}/{item['repository']}",
                "source": item["source"],
                "tag": item["tag"],
                "url": item["public_url"],
            }
            for item in manifest_documents
            if isinstance(item, dict)
        }
        release_invalid = (
            not isinstance(release, dict)
            or manifest_record.get("format") != "ats-public-pdf-link-bindings/2"
            or release.get("link_manifest") != "docs/PDF_LINK_BINDING_MANIFEST.json"
            or release.get("link_manifest_sha256") != _sha256(manifest)
            or release.get("renderer") != "tools/build_tci_whitepaper_pdf.py"
            or release.get("renderer_configuration") != "ats-publication-renderer/v1"
            or release.get("renderer_sha256") != _sha256(renderer)
            or release.get("bindings") != expected_bindings
            or len(expected_bindings) != len(manifest_documents) + len(manifest_repositories)
            or not isinstance(documents, dict)
            or documents != expected_documents
            or any(
                not isinstance(file_records.get(path), dict)
                or file_records[path].get("bytes") != (root / path).stat().st_size
                for path in expected
            )
        )
    if base_invalid or release_invalid:
        raise RuntimeError("PDF/source provenance mismatch")


def create_export(destination: Path) -> dict[str, object]:
    root = Path(_git(Path.cwd(), "rev-parse", "--show-toplevel"))
    status = _git(root, "status", "--porcelain")
    if status:
        raise RuntimeError("source checkout must be clean before export")

    destination = destination.resolve()
    if destination.exists():
        raise RuntimeError(f"destination already exists: {destination}")
    if destination == root or root in destination.parents:
        raise RuntimeError("destination must be outside the source checkout")

    commit = _git(root, "rev-parse", "HEAD")
    tree = _git(root, "show", "-s", "--format=%T", "HEAD")
    destination.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="ats-public-export-") as temporary:
        archive = Path(temporary) / "source.tar"
        with archive.open("wb") as stream:
            subprocess.run(
                ["git", "archive", "--format=tar", "HEAD"],
                cwd=root,
                check=True,
                stdout=stream,
            )
        destination.mkdir()
        with tarfile.open(archive, "r") as source:
            source.extractall(destination, filter="data")

    files: list[dict[str, object]] = []
    private_matches: list[dict[str, object]] = []
    for path in sorted(item for item in destination.rglob("*") if item.is_file()):
        relative = path.relative_to(destination).as_posix()
        if any(relative == prefix or relative.startswith(prefix) for prefix in EXCLUDED_PREFIXES):
            raise RuntimeError(f"excluded path survived export: {relative}")
        if _private_configuration(relative, path):
            raise RuntimeError(f"private configuration survived export: {relative}")
        matches = _scan_text(path)
        if matches:
            allowed_hash = SYNTHETIC_FIXTURE_HASHES.get(relative)
            if allowed_hash is None or _sha256(path) != allowed_hash:
                private_matches.append({"path": relative, "patterns": matches})
        files.append(
            {
                "path": relative,
                "bytes": path.stat().st_size,
                "sha256": _sha256(path),
            }
        )

    if private_matches:
        raise RuntimeError(
            "private-pattern scan failed: "
            + json.dumps(private_matches, sort_keys=True, separators=(",", ":"))
        )

    markdown_links_checked = _check_markdown_links(destination)
    _check_claim_provenance(destination)
    _check_pdf_provenance(destination)

    manifest: dict[str, object] = {
        "schema": "ats-public-export-v1",
        "source_commit": commit,
        "source_tree": tree,
        "excluded_prefixes": list(EXCLUDED_PREFIXES),
        "file_count": len(files),
        "markdown_links_checked": markdown_links_checked,
        "files": files,
    }
    manifest_path = destination / "PUBLIC_EXPORT_MANIFEST.json"
    manifest_path.write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    summary = {
        "status": "verified",
        "source_commit": commit,
        "source_tree": tree,
        "file_count": len(files),
        "markdown_links_checked": markdown_links_checked,
        "manifest_sha256": _sha256(manifest_path),
        "destination": str(destination),
    }
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    arguments = parser.parse_args()
    print(json.dumps(create_export(arguments.destination), sort_keys=True))


if __name__ == "__main__":
    main()
