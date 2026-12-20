"""Focused tests for deterministic PDF release preparation."""

from __future__ import annotations

import json
from pathlib import Path
from typing import cast

import pytest
from pypdf import PdfWriter
from pypdf.generic import RectangleObject

from tools.build_tci_whitepaper_pdf import render
from tools.create_public_export import DESIGN_PDF, PUBLIC_PDF_SOURCES
from tools.pdf_release import (
    END_MARKER,
    START_MARKER,
    bind_links,
    update_provenance,
    verify_annotations,
)


def _manifest(*, bound: bool = True, fixture: bool = True) -> dict[str, object]:
    documents = []
    for index, (pdf, source) in enumerate(sorted(PUBLIC_PDF_SOURCES.items()), 1):
        documents.append(
            {
                "id": f"document-{index}",
                "label": f"Document {index}",
                "source": source,
                "pdf": pdf,
                "owner": "fixture-owner",
                "repository": "project",
                "tag": "v1.0.0",
                "asset": f"document-{index}.pdf",
                "public_url": (
                    f"https://github.com/fixture-owner/project/releases/download/v1.0.0/document-{index}.pdf"
                    if bound
                    else None
                ),
                "placeholder": f"PUBLIC_URL_DOCUMENT_{index}",
            }
        )
    return {
        "format": "ats-public-pdf-link-bindings/2",
        "policy": {
            "allowed_scheme": "https",
            "bind_only_to_reviewed_release_coordinates": True,
            "unbound_candidate_pdfs_are_link_free": True,
            "fixture_mode": fixture,
            "immutable_url_patterns": [
                r"https://github\.com/fixture-owner/project/releases/tag/v[0-9]+\.[0-9]+\.[0-9]+",
                r"https://github\.com/fixture-owner/project/releases/download/v[0-9]+\.[0-9]+\.[0-9]+/[A-Za-z0-9._-]+",
            ],
            "release_gate": "Fixture only.",
        },
        "documents": documents,
        "repositories": [
            {
                "id": "repository",
                "label": "Repository Release",
                "owner": "fixture-owner",
                "repository": "project",
                "tag": "v1.0.0",
                "public_url": (
                    "https://github.com/fixture-owner/project/releases/tag/v1.0.0" if bound else None
                ),
                "placeholder": "PUBLIC_URL_REPOSITORY",
            }
        ],
        "site": {
            "proposed_url": "https://site.example.test/research/",
            "public_url": None,
            "placeholder": "PUBLIC_URL_SITE",
        },
    }


def _write_manifest(path: Path, manifest: dict[str, object]) -> None:
    path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


def _write_sources(root: Path) -> None:
    for source in PUBLIC_PDF_SOURCES.values():
        path = root / source
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("# Fixture\n\n**Author:** Mark Strachan\n", encoding="utf-8")


def _write_pdfs(root: Path, urls: list[str]) -> None:
    for pdf in PUBLIC_PDF_SOURCES:
        path = root / pdf
        path.parent.mkdir(parents=True, exist_ok=True)
        writer = PdfWriter()
        writer.add_blank_page(width=612, height=792)
        for index, url in enumerate(urls):
            top = 760 - index * 12
            writer.add_uri(0, url, RectangleObject((24, top, 580, top + 10)))
        with path.open("wb") as stream:
            writer.write(stream)


def _render_pdfs(root: Path) -> None:
    for pdf, source in PUBLIC_PDF_SOURCES.items():
        destination = root / pdf
        destination.parent.mkdir(parents=True, exist_ok=True)
        render(root / source, destination, "Release fixture")


def _bound_urls(manifest: dict[str, object]) -> list[str]:
    documents = cast(list[dict[str, object]], manifest["documents"])
    repositories = cast(list[dict[str, object]], manifest["repositories"])
    entries = [*documents, *repositories]
    return [cast(str, item["public_url"]) for item in entries if item["public_url"] is not None]


def test_binding_is_deterministic_and_checkable(tmp_path: Path) -> None:
    manifest = _manifest()
    manifest_path = tmp_path / "manifest.json"
    _write_manifest(manifest_path, manifest)
    _write_sources(tmp_path)

    changed = bind_links(tmp_path, manifest_path)
    assert set(changed) == set(PUBLIC_PDF_SOURCES.values())
    assert bind_links(tmp_path, manifest_path) == []
    assert bind_links(tmp_path, manifest_path, check=True) == []
    for source in PUBLIC_PDF_SOURCES.values():
        text = (tmp_path / source).read_text(encoding="utf-8")
        assert text.count(START_MARKER) == text.count(END_MARKER) == 1
        assert text.count("https://github.com/fixture-owner/project/") == 5


def test_unbound_fixture_is_explicit_and_production_fails_closed(tmp_path: Path) -> None:
    manifest = _manifest(bound=False)
    manifest_path = tmp_path / "manifest.json"
    _write_manifest(manifest_path, manifest)
    _write_sources(tmp_path)

    with pytest.raises(ValueError, match="remain unbound"):
        bind_links(tmp_path, manifest_path)
    bind_links(tmp_path, manifest_path, allow_unbound_fixture=True)
    assert "intentionally unbound" in next(
        (tmp_path / source).read_text(encoding="utf-8") for source in PUBLIC_PDF_SOURCES.values()
    )
    _write_pdfs(tmp_path, [])
    verify_annotations(tmp_path, manifest_path, allow_unbound_fixture=True)

    manifest["policy"]["fixture_mode"] = False  # type: ignore[index]
    _write_manifest(manifest_path, manifest)
    with pytest.raises(ValueError, match="remain unbound"):
        bind_links(tmp_path, manifest_path, allow_unbound_fixture=True)


def test_fixture_mode_is_forbidden_for_the_canonical_manifest(tmp_path: Path) -> None:
    manifest = _manifest(bound=False)
    manifest_path = tmp_path / "docs/PDF_LINK_BINDING_MANIFEST.json"
    manifest_path.parent.mkdir(parents=True)
    _write_manifest(manifest_path, manifest)
    _write_sources(tmp_path)
    with pytest.raises(ValueError, match="forbidden for the canonical"):
        bind_links(tmp_path, manifest_path, allow_unbound_fixture=True)


@pytest.mark.parametrize(
    "url",
    [
        "http://github.com/fixture-owner/project/releases/tag/v1.0.0",
        "https://github.com/fixture-owner/project/main/document.pdf",
        "https://github.com/fixture-owner/project/releases/tag/v1.0.0?replace=1",
    ],
)
def test_non_https_or_mutable_urls_are_rejected(tmp_path: Path, url: str) -> None:
    manifest = _manifest()
    manifest["repositories"][0]["public_url"] = url  # type: ignore[index]
    manifest_path = tmp_path / "manifest.json"
    _write_manifest(manifest_path, manifest)
    _write_sources(tmp_path)
    with pytest.raises(ValueError, match="immutable HTTPS policy"):
        bind_links(tmp_path, manifest_path)


def test_document_url_must_be_a_direct_release_asset(tmp_path: Path) -> None:
    manifest = _manifest()
    documents = cast(list[dict[str, object]], manifest["documents"])
    documents[0]["public_url"] = "https://github.com/fixture-owner/project/releases/tag/v1.0.0"
    manifest_path = tmp_path / "manifest.json"
    _write_manifest(manifest_path, manifest)
    _write_sources(tmp_path)
    with pytest.raises(ValueError, match="immutable HTTPS policy"):
        bind_links(tmp_path, manifest_path)


def test_url_must_match_its_reserved_release_coordinates(tmp_path: Path) -> None:
    manifest = _manifest()
    documents = cast(list[dict[str, object]], manifest["documents"])
    documents[0]["public_url"] = (
        "https://github.com/fixture-owner/project/releases/download/v1.0.0/wrong.pdf"
    )
    manifest_path = tmp_path / "manifest.json"
    _write_manifest(manifest_path, manifest)
    _write_sources(tmp_path)
    with pytest.raises(ValueError, match="immutable HTTPS policy"):
        bind_links(tmp_path, manifest_path)


@pytest.mark.parametrize("declared", ["../outside.md", "C:/outside.md", "docs\\outside.md"])
def test_manifest_source_paths_are_repository_relative(tmp_path: Path, declared: str) -> None:
    manifest = _manifest()
    documents = cast(list[dict[str, object]], manifest["documents"])
    documents[0]["source"] = declared
    manifest_path = tmp_path / "manifest.json"
    _write_manifest(manifest_path, manifest)
    _write_sources(tmp_path)
    with pytest.raises(ValueError, match="normalized repository"):
        bind_links(tmp_path, manifest_path)


def test_site_url_cannot_be_bound_during_gate_b(tmp_path: Path) -> None:
    manifest = _manifest()
    site = cast(dict[str, object], manifest["site"])
    site["public_url"] = "https://site.example.test/research/"
    manifest_path = tmp_path / "manifest.json"
    _write_manifest(manifest_path, manifest)
    _write_sources(tmp_path)
    with pytest.raises(ValueError, match="Gate C"):
        bind_links(tmp_path, manifest_path)


def test_annotation_verifier_rejects_missing_and_extra_urls(tmp_path: Path) -> None:
    manifest = _manifest()
    manifest_path = tmp_path / "manifest.json"
    _write_manifest(manifest_path, manifest)
    urls = _bound_urls(manifest)

    _write_pdfs(tmp_path, urls)
    verify_annotations(tmp_path, manifest_path)

    _write_pdfs(tmp_path, urls[:-1])
    with pytest.raises(ValueError, match="missing="):
        verify_annotations(tmp_path, manifest_path)

    _write_pdfs(tmp_path, [*urls, "https://github.com/fixture-owner/project/releases/tag/v9.9.9"])
    with pytest.raises(ValueError, match="extra="):
        verify_annotations(tmp_path, manifest_path)


def test_annotation_verifier_rejects_non_https_annotation(tmp_path: Path) -> None:
    manifest = _manifest()
    manifest_path = tmp_path / "manifest.json"
    _write_manifest(manifest_path, manifest)
    _write_pdfs(tmp_path, ["http://github.com/fixture-owner/project/releases/tag/v1.0.0"])
    with pytest.raises(ValueError, match="not HTTPS"):
        verify_annotations(tmp_path, manifest_path)


def test_real_renderer_emits_exact_manifest_url_set(tmp_path: Path) -> None:
    manifest = _manifest()
    manifest_path = tmp_path / "manifest.json"
    _write_manifest(manifest_path, manifest)
    _write_sources(tmp_path)
    bind_links(tmp_path, manifest_path)
    _render_pdfs(tmp_path)
    verify_annotations(tmp_path, manifest_path)


def test_provenance_update_is_deterministic_and_checkable(tmp_path: Path) -> None:
    inventory = {DESIGN_PDF, *PUBLIC_PDF_SOURCES, *PUBLIC_PDF_SOURCES.values()}
    for index, name in enumerate(sorted(inventory)):
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(f"fixture-{index}".encode())
    destination = tmp_path / "output/pdf/public-pdf-provenance.json"

    manifest = _manifest()
    manifest_path = tmp_path / "manifest.json"
    _write_manifest(manifest_path, manifest)
    renderer = tmp_path / "tools/build_tci_whitepaper_pdf.py"
    renderer.parent.mkdir(parents=True, exist_ok=True)
    renderer.write_text("# fixture renderer\n", encoding="utf-8")

    assert update_provenance(tmp_path, destination, manifest_path)
    first = destination.read_bytes()
    payload = json.loads(first)
    assert payload["format"] == "ats-public-pdf-provenance/2"
    assert payload["release"]["link_manifest_sha256"]
    assert payload["release"]["renderer_sha256"]
    assert len(payload["release"]["bindings"]) == 5
    assert not update_provenance(tmp_path, destination, manifest_path)
    assert not update_provenance(tmp_path, destination, manifest_path, check=True)
    assert destination.read_bytes() == first

    (tmp_path / next(iter(inventory))).write_bytes(b"changed")
    with pytest.raises(ValueError, match="stale"):
        update_provenance(tmp_path, destination, manifest_path, check=True)


def test_provenance_refuses_unbound_release_coordinates(tmp_path: Path) -> None:
    manifest = _manifest(bound=False)
    manifest_path = tmp_path / "manifest.json"
    _write_manifest(manifest_path, manifest)
    with pytest.raises(ValueError, match="requires bound URLs"):
        update_provenance(tmp_path, tmp_path / "provenance.json", manifest_path)
