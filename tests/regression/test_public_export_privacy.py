"""Release export guards for operational config, public links, and artifact provenance."""

from __future__ import annotations

import json
import shutil
import tarfile
from pathlib import Path
from types import SimpleNamespace
from typing import BinaryIO

import pytest

from tools import create_public_export as export

ROOT = Path(__file__).resolve().parents[2]


def test_portfolio_context_is_excluded() -> None:
    excluded = "docs/architecture/portfolio-context.md"
    assert excluded in export.EXCLUDED_PREFIXES
    assert (excluded + " export-ignore") in (ROOT / ".gitattributes").read_text().splitlines()
    internal = ROOT / excluded
    if internal.is_file():
        assert export._scan_text(internal)


def test_superseded_designs_are_excluded_and_current_design_is_selected() -> None:
    excluded = {
        "docs/ATS_ARCHITECTURE_V1.md",
        "docs/ImplementationCheckpoint.md",
        "docs/design/IntelligentAdversarialTestingDesign.md",
        "docs/design/exports/IntelligentAdversarialTestingDesign.html",
        "docs/design/exports/IntelligentAdversarialTestingDesign.pdf",
    }
    attributes = (ROOT / ".gitattributes").read_text(encoding="utf-8").splitlines()
    assert excluded.issubset(export.EXCLUDED_PREFIXES)
    assert all((path + " export-ignore") in attributes for path in excluded)
    assert export.DESIGN_PDF == "docs/design/exports/AdversarialTestingSystemDesign.pdf"

    index = (ROOT / "docs/PUBLICATION_INDEX.md").read_text(encoding="utf-8")
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    for path in excluded:
        assert path not in index
        assert path not in readme


@pytest.mark.parametrize(
    "note",
    [
        f"- {'Managed'} {'checkout'}: {Path('fictional') / 'repo'}",
        f"{chr(96)}lane-demo{chr(96)} {'binds the'} fictional profile",
        f"{'Executor'} {'profile mapping'}: lane-demo to profile-demo",
        f"{'Network'} {'endpoint'}: 192.0.2.4",
        f"Execution is {'mounted by'} {'Agent Canvas'} on an example system.",
    ],
)
def test_private_portfolio_content_is_detected_in_renamed_notes(
    tmp_path: Path,
    note: str,
) -> None:
    path = tmp_path / "renamed.txt"
    path.write_text(note, encoding="utf-8")
    assert export._scan_text(path)
    path.write_text("Public ATS and TCI are maintained in separate repositories.", encoding="utf-8")
    assert not export._scan_text(path)


def test_renamed_portfolio_note_blocks_manifest_creation(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    source = tmp_path / "source"
    source.mkdir()
    destination = tmp_path / "export"
    monkeypatch.chdir(source)
    (source / "renamed.md").write_text(
        f"- {'Managed'} {'checkout'}: fictional/team/repo\n", encoding="utf-8"
    )

    def git_fixture(root: Path, *args: str) -> str:
        if args == ("rev-parse", "--show-toplevel"):
            return str(source)
        if args == ("status", "--porcelain"):
            return ""
        return "a" * 40

    def archive_fixture(
        argv: list[str],
        *,
        cwd: Path,
        check: bool,
        stdout: BinaryIO,
    ) -> None:
        assert argv == ["git", "archive", "--format=tar", "HEAD"] and cwd == source and check
        with tarfile.open(fileobj=stdout, mode="w") as archive:
            archive.add(source / "renamed.md", arcname="renamed.md")

    monkeypatch.setattr(export, "_git", git_fixture)
    monkeypatch.setattr(export, "subprocess", SimpleNamespace(run=archive_fixture))
    with pytest.raises(RuntimeError, match="private-pattern scan failed"):
        export.create_export(destination)
    assert not (destination / "PUBLIC_EXPORT_MANIFEST.json").exists()


def test_executor_map_and_equivalent_routing_configs_are_refused(tmp_path: Path) -> None:
    excluded = "config/" + "executors.json"
    assert excluded in export.EXCLUDED_PREFIXES
    assert (excluded + " export-ignore") in (ROOT / ".gitattributes").read_text().splitlines()
    assert export._private_configuration(excluded, tmp_path / "unused")
    assert export._private_configuration("config/tci/extra.yaml", tmp_path / "unused")
    allowed = "config/tci/v1.0.1-candidate.json"
    assert not export._private_configuration(allowed, ROOT / allowed)
    moved = tmp_path / "settings.yml"
    moved.write_text("transport_ref: example\ncredential_ref: placeholder\n", encoding="utf-8")
    assert export._private_configuration("moved/settings.yml", moved)
    assert export._private_configuration(allowed, moved)


def test_public_model_free_guide_avoids_private_record_locators(tmp_path: Path) -> None:
    guide = ROOT / "docs/operations/MODEL_FREE_ACCEPTANCE.md"
    assert not export._scan_text(guide)
    example = tmp_path / "synthetic.md"
    locator = Path("local") / "collections" / "example"
    example.write_text(f"Read {locator.as_posix()}/ first.")
    assert export._scan_text(example)


@pytest.mark.parametrize(
    "target", ["../offsite.md", "fixture.md#missing", "file:" + "///elsewhere"]
)
def test_public_links_reject_outside_paths_and_missing_anchors(
    tmp_path: Path,
    target: str,
) -> None:
    bundle = tmp_path / "bundle"
    bundle.mkdir()
    (tmp_path / "offsite.md").touch()
    (bundle / "fixture.md").write_text("## Expected anchor\n")
    (bundle / "guide.md").write_text(f"[fixture]({target})\n")
    with pytest.raises(RuntimeError, match="export link check failed"):
        export._check_markdown_links(bundle)


def test_recovery_and_jitter_citations_reject_misattributed_campaigns(tmp_path: Path) -> None:
    relative = Path("docs/EVIDENCE_TO_CLAIM_CROSSWALK.md")
    (tmp_path / relative.parent).mkdir()
    original = (ROOT / relative).read_text(encoding="utf-8")
    (tmp_path / relative).write_text(original, encoding="utf-8")
    export._check_claim_provenance(tmp_path)
    for correct, wrong, claim in (
        ("TASK-054-r1", "TASK-052-r1", "TCI-RECOVERY-001"),
        ("TASK-056-r1", "TASK-053-r1", "TCI-JITTER-001"),
    ):
        (tmp_path / relative).write_text(original.replace(correct, wrong), encoding="utf-8")
        with pytest.raises(RuntimeError, match=claim):
            export._check_claim_provenance(tmp_path)


def test_public_pdf_provenance_refuses_stale_source_and_changed_pdf(tmp_path: Path) -> None:
    reviewed = {
        export.DESIGN_PDF,
        *export.PUBLIC_PDF_SOURCES,
        *export.PUBLIC_PDF_SOURCES.values(),
    }
    for name in (
        export.PDF_PROVENANCE,
        "docs/PDF_LINK_BINDING_MANIFEST.json",
        "tools/build_tci_whitepaper_pdf.py",
        *sorted(reviewed),
    ):
        destination = tmp_path / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, destination)
    export._check_pdf_provenance(tmp_path)
    for name in sorted(reviewed):
        destination = tmp_path / name
        destination.write_bytes(b"stale or substituted")
        with pytest.raises(RuntimeError, match="PDF/source provenance mismatch"):
            export._check_pdf_provenance(tmp_path)
        shutil.copyfile(ROOT / name, destination)
    unknown = tmp_path / "unreviewed.pdf"
    unknown.write_bytes(json.dumps({"purpose": "synthetic fixture"}).encode())
    with pytest.raises(RuntimeError, match="PDF/source provenance mismatch"):
        export._check_pdf_provenance(tmp_path)


def test_bound_v2_link_manifest_requires_v2_provenance(tmp_path: Path) -> None:
    reviewed = {
        export.DESIGN_PDF,
        *export.PUBLIC_PDF_SOURCES,
        *export.PUBLIC_PDF_SOURCES.values(),
    }
    for name in (
        export.PDF_PROVENANCE,
        "tools/build_tci_whitepaper_pdf.py",
        *sorted(reviewed),
    ):
        destination = tmp_path / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, destination)
    provenance_path = tmp_path / export.PDF_PROVENANCE
    provenance = json.loads(provenance_path.read_text(encoding="utf-8"))
    assert provenance["format"] == "ats-public-pdf-provenance/2"
    provenance_path.write_text(
        json.dumps(
            {
                "files": {
                    name: record["sha256"] for name, record in provenance["files"].items()
                },
                "format": "ats-public-pdf-provenance/1",
            },
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
        newline="\n",
    )
    manifest = json.loads((ROOT / "docs/PDF_LINK_BINDING_MANIFEST.json").read_text())
    for item in manifest["documents"]:
        item["public_url"] = (
            f"https://github.com/{item['owner']}/{item['repository']}/releases/"
            f"download/{item['tag']}/{item['asset']}"
        )
    for item in manifest["repositories"]:
        item["public_url"] = (
            f"https://github.com/{item['owner']}/{item['repository']}/releases/tag/{item['tag']}"
        )
    manifest_path = tmp_path / "docs/PDF_LINK_BINDING_MANIFEST.json"
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    with pytest.raises(RuntimeError, match="PDF/source provenance mismatch"):
        export._check_pdf_provenance(tmp_path)


def test_reader_pdf_link_manifest_is_complete_and_explicit() -> None:
    manifest = json.loads((ROOT / "docs/PDF_LINK_BINDING_MANIFEST.json").read_text())
    assert manifest["format"] == "ats-public-pdf-link-bindings/2"
    assert manifest["policy"]["allowed_scheme"] == "https"
    assert manifest["policy"]["bind_only_to_reviewed_release_coordinates"] is True
    expected = set(export.PUBLIC_PDF_SOURCES)
    documents = {item["pdf"]: item for item in manifest["documents"]}
    assert set(documents) == expected
    for item in documents.values():
        assert item["owner"] == "mstracha"
        assert item["repository"] == "adversarial-testing-system"
        assert item["tag"] == "v1.0.0"
        assert item["asset"] == item["pdf"].rsplit("/", 1)[-1]
        public_url = item["public_url"]
        if public_url is None:
            assert item["placeholder"].startswith("PUBLIC_URL_")
        else:
            assert public_url.startswith("https://")
