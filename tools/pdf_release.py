"""Bind reviewed release links and verify reader-facing PDF release artifacts."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import Counter
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import NotRequired, TypedDict, cast
from urllib.parse import unquote, urlsplit

from pypdf import PdfReader
from pypdf.generic import ArrayObject, DictionaryObject, IndirectObject

from tools.create_public_export import DESIGN_PDF, PDF_PROVENANCE, PUBLIC_PDF_SOURCES

ROOT = Path(__file__).resolve().parents[1]
START_MARKER = "<!-- PDF_RELEASE_LINKS:START -->"
END_MARKER = "<!-- PDF_RELEASE_LINKS:END -->"
FORMAT = "ats-public-pdf-link-bindings/2"
PROVENANCE_FORMAT = "ats-public-pdf-provenance/2"
RENDERER = "tools/build_tci_whitepaper_pdf.py"
RENDERER_CONFIG = "ats-publication-renderer/v1"
PRODUCTION_MANIFEST = "docs/PDF_LINK_BINDING_MANIFEST.json"


class LinkEntry(TypedDict):
    id: str
    label: str
    public_url: str | None
    owner: str
    repository: str
    tag: str
    placeholder: NotRequired[str]


class DocumentEntry(LinkEntry):
    source: str
    pdf: str
    asset: str


class Policy(TypedDict):
    allowed_scheme: str
    bind_only_to_reviewed_release_coordinates: bool
    unbound_candidate_pdfs_are_link_free: bool
    fixture_mode: bool
    immutable_url_patterns: list[str]
    release_gate: str


class SiteEntry(TypedDict):
    proposed_url: str
    public_url: str | None
    placeholder: str


class Manifest(TypedDict):
    format: str
    policy: Policy
    documents: list[DocumentEntry]
    repositories: list[LinkEntry]
    site: SiteEntry


def _load_manifest(path: Path) -> Manifest:
    data = cast(object, json.loads(path.read_text(encoding="utf-8")))
    if not isinstance(data, dict) or data.get("format") != FORMAT:
        raise ValueError("unsupported PDF link-binding manifest")
    manifest = cast(Manifest, data)
    policy = manifest.get("policy")
    if (
        not isinstance(policy, dict)
        or policy.get("allowed_scheme") != "https"
        or policy.get("bind_only_to_reviewed_release_coordinates") is not True
        or not isinstance(policy.get("fixture_mode"), bool)
        or not isinstance(policy.get("immutable_url_patterns"), list)
        or not policy["immutable_url_patterns"]
    ):
        raise ValueError("invalid or incomplete PDF URL policy")
    documents = manifest.get("documents")
    repositories = manifest.get("repositories")
    if not isinstance(documents, list) or not documents or not isinstance(repositories, list):
        raise ValueError("manifest document or repository inventory is missing")
    expected = set(PUBLIC_PDF_SOURCES)
    observed = {item.get("pdf") for item in documents if isinstance(item, dict)}
    if observed != expected:
        raise ValueError("manifest PDF inventory does not match the reader-facing PDF inventory")
    identifiers: list[str] = []
    placeholders: list[str] = []
    for item in [*documents, *repositories]:
        if not isinstance(item, dict):
            raise TypeError("manifest link entry is not an object")
        if not isinstance(item.get("id"), str) or not item["id"].strip():
            raise ValueError("manifest link entry has invalid id")
        if not isinstance(item.get("label"), str) or not item["label"].strip():
            raise ValueError("manifest link entry has invalid label")
        if not isinstance(item.get("owner"), str) or not item["owner"].strip():
            raise ValueError("manifest link entry has invalid owner")
        if not isinstance(item.get("repository"), str) or not item["repository"].strip():
            raise ValueError("manifest link entry has invalid repository")
        if not isinstance(item.get("tag"), str) or not item["tag"].strip():
            raise ValueError("manifest link entry has invalid tag")
        if item in documents and (
            not isinstance(item.get("asset"), str) or not item["asset"].strip()
        ):
            raise ValueError(f"manifest document has invalid asset: {item['id']}")
        identifiers.append(item["id"])
        url = item.get("public_url")
        if url is None:
            placeholder = item.get("placeholder")
            if not isinstance(placeholder, str) or not placeholder.startswith("PUBLIC_URL_"):
                raise ValueError(f"unbound link has no explicit placeholder: {item['id']}")
            placeholders.append(placeholder)
        elif not isinstance(url, str):
            raise ValueError(f"public URL is not a string: {item['id']}")
    if len(identifiers) != len(set(identifiers)) or len(placeholders) != len(set(placeholders)):
        raise ValueError("manifest IDs and placeholders must be unique")
    site = manifest.get("site")
    if not isinstance(site, dict) or site.get("public_url") is not None:
        raise ValueError("the website URL is unbound until the separate Gate C workflow")
    _validate_bound_urls(manifest)
    return manifest


def _validate_bound_urls(manifest: Manifest) -> None:
    patterns = [re.compile(pattern) for pattern in manifest["policy"]["immutable_url_patterns"]]
    urls: list[str] = []
    entries: list[tuple[LinkEntry, str]] = [
        *((item, _reserved_url(item, asset=item["asset"])) for item in manifest["documents"]),
        *((item, _reserved_url(item)) for item in manifest["repositories"]),
    ]
    for item, reserved_url in entries:
        url = item["public_url"]
        if url is None:
            continue
        split = urlsplit(url)
        if (
            split.scheme != "https"
            or not split.netloc
            or split.username is not None
            or split.password is not None
            or split.query
            or split.fragment
            or url != reserved_url
            or not any(pattern.fullmatch(url) for pattern in patterns)
        ):
            raise ValueError(f"URL does not satisfy the immutable HTTPS policy: {item['id']}")
        urls.append(url)
    if len(urls) != len(set(urls)):
        raise ValueError("bound public URLs must be unique")


def _reserved_url(item: LinkEntry, *, asset: str | None = None) -> str:
    base = f"https://github.com/{item['owner']}/{item['repository']}/releases"
    if asset is None:
        return f"{base}/tag/{item['tag']}"
    return f"{base}/download/{item['tag']}/{asset}"


def _bound_entries(manifest: Manifest) -> list[LinkEntry]:
    return [
        item
        for item in [*manifest["documents"], *manifest["repositories"]]
        if item["public_url"] is not None
    ]


def _repo_path(root: Path, declared: str, *, suffix: str) -> Path:
    pure = PurePosixPath(declared)
    windows = PureWindowsPath(declared)
    if (
        not declared
        or "\\" in declared
        or pure.is_absolute()
        or bool(windows.drive)
        or Path(declared).is_absolute()
        or "." in pure.parts
        or ".." in pure.parts
        or pure.as_posix() != declared
        or not declared.endswith(suffix)
    ):
        raise ValueError(f"manifest path is not a normalized repository {suffix} path: {declared}")
    resolved = (root / Path(*pure.parts)).resolve()
    try:
        resolved.relative_to(root.resolve())
    except ValueError as exc:
        raise ValueError(f"manifest path escapes the repository: {declared}") from exc
    return resolved


def _fixture_allowed(
    root: Path,
    manifest_path: Path,
    manifest: Manifest,
    requested: bool,
) -> bool:
    if not requested or not manifest["policy"]["fixture_mode"]:
        return False
    canonical = (root / PRODUCTION_MANIFEST).resolve()
    if manifest_path.resolve() == canonical:
        raise ValueError("fixture mode is forbidden for the canonical production manifest")
    return True


def _generated_section(manifest: Manifest) -> str:
    lines = [START_MARKER, "## Immutable Release Links", ""]
    entries = _bound_entries(manifest)
    if entries:
        lines.extend(f"- [{item['label']}]({item['public_url']})" for item in entries)
    else:
        lines.append("Release links are intentionally unbound in this fixture.")
    lines.extend(["", END_MARKER])
    return "\n".join(lines)


def _replace_generated_section(source: str, section: str) -> str:
    starts = source.count(START_MARKER)
    ends = source.count(END_MARKER)
    if starts != ends or starts > 1:
        raise ValueError("release-link markers are unbalanced or duplicated")
    if starts == 1:
        before, remainder = source.split(START_MARKER, 1)
        _, after = remainder.split(END_MARKER, 1)
        return before.rstrip() + "\n\n" + section + after
    return source.rstrip() + "\n\n" + section + "\n"


def bind_links(
    root: Path,
    manifest_path: Path,
    *,
    allow_unbound_fixture: bool = False,
    check: bool = False,
) -> list[str]:
    manifest = _load_manifest(manifest_path)
    unbound = [
        item["id"]
        for item in [*manifest["documents"], *manifest["repositories"]]
        if item["public_url"] is None
    ]
    fixture_allowed = _fixture_allowed(root, manifest_path, manifest, allow_unbound_fixture)
    if unbound and not fixture_allowed:
        raise ValueError("required release URLs remain unbound: " + ", ".join(unbound))
    section = _generated_section(manifest)
    changed: list[str] = []
    replacements: list[tuple[Path, str]] = []
    for item in manifest["documents"]:
        path = _repo_path(root, item["source"], suffix=".md")
        if not path.is_file():
            raise ValueError(f"manifest source does not exist: {item['source']}")
        original = path.read_text(encoding="utf-8")
        updated = _replace_generated_section(original, section)
        if updated != original:
            changed.append(item["source"])
            replacements.append((path, updated))
    if check and changed:
        raise ValueError("generated release-link sections are stale: " + ", ".join(changed))
    if not check:
        for path, content in replacements:
            temporary = path.with_name(path.name + ".tmp")
            temporary.write_text(content, encoding="utf-8", newline="\n")
            temporary.replace(path)
    return changed


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def update_provenance(
    root: Path,
    destination: Path,
    manifest_path: Path,
    *,
    check: bool = False,
) -> bool:
    manifest = _load_manifest(manifest_path)
    unbound = [
        item["id"]
        for item in [*manifest["documents"], *manifest["repositories"]]
        if item["public_url"] is None
    ]
    if unbound:
        raise ValueError("release provenance requires bound URLs: " + ", ".join(unbound))
    inventory = {DESIGN_PDF, *PUBLIC_PDF_SOURCES, *PUBLIC_PDF_SOURCES.values()}
    files = {
        name: {
            "bytes": (root / name).stat().st_size,
            "sha256": _sha256(root / name),
        }
        for name in sorted(inventory)
    }
    payload = {
        "files": files,
        "format": PROVENANCE_FORMAT,
        "release": {
            "bindings": {
                item["id"]: item["public_url"]
                for item in [*manifest["documents"], *manifest["repositories"]]
            },
            "link_manifest": manifest_path.relative_to(root).as_posix(),
            "link_manifest_sha256": _sha256(manifest_path),
            "renderer": RENDERER,
            "renderer_configuration": RENDERER_CONFIG,
            "renderer_sha256": _sha256(root / RENDERER),
            "documents": {
                item["id"]: {
                    "asset": item["asset"],
                    "pdf": item["pdf"],
                    "repository": f"{item['owner']}/{item['repository']}",
                    "source": item["source"],
                    "tag": item["tag"],
                    "url": item["public_url"],
                }
                for item in manifest["documents"]
            },
        },
    }
    encoded = json.dumps(payload, indent=2, sort_keys=True) + "\n"
    current = destination.read_text(encoding="utf-8") if destination.exists() else ""
    changed = current != encoded
    if check and changed:
        raise ValueError("PDF provenance inventory is stale")
    if changed and not check:
        temporary = destination.with_name(destination.name + ".tmp")
        temporary.write_text(encoded, encoding="utf-8", newline="\n")
        temporary.replace(destination)
    return changed


def _uri_annotations(path: Path) -> Counter[str]:
    pdf = PdfReader(path, strict=True)
    observed: Counter[str] = Counter()
    for page in pdf.pages:
        annotations = page.get("/Annots", ArrayObject())
        for annotation in annotations:
            item = annotation.get_object() if isinstance(annotation, IndirectObject) else annotation
            if not isinstance(item, DictionaryObject):
                raise TypeError(f"PDF annotation is not a dictionary: {path}")
            action = item.get("/A")
            if isinstance(action, IndirectObject):
                action = action.get_object()
            if isinstance(action, DictionaryObject) and "/URI" in action:
                uri = unquote(str(action["/URI"]))
                if urlsplit(uri).scheme != "https":
                    raise ValueError(f"PDF URI annotation is not HTTPS: {path}")
                observed[uri] += 1
    return observed


def verify_annotations(
    root: Path, manifest_path: Path, *, allow_unbound_fixture: bool = False
) -> None:
    manifest = _load_manifest(manifest_path)
    unbound = [
        item["id"]
        for item in [*manifest["documents"], *manifest["repositories"]]
        if item["public_url"] is None
    ]
    fixture_allowed = _fixture_allowed(root, manifest_path, manifest, allow_unbound_fixture)
    if unbound and not fixture_allowed:
        raise ValueError("required release URLs remain unbound: " + ", ".join(unbound))
    expected = Counter(
        item["public_url"]
        for item in [*manifest["documents"], *manifest["repositories"]]
        if item["public_url"] is not None
    )
    for item in manifest["documents"]:
        pdf = _repo_path(root, item["pdf"], suffix=".pdf")
        if not pdf.is_file():
            raise ValueError(f"manifest PDF does not exist: {item['pdf']}")
        observed = _uri_annotations(pdf)
        if set(observed) != set(expected):
            missing = set(expected) - set(observed)
            extra = set(observed) - set(expected)
            raise ValueError(
                f"PDF URI annotations differ from the manifest for {item['pdf']}; "
                f"missing={sorted(missing)}, extra={sorted(extra)}"
            )


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument(
        "--manifest", type=Path, default=Path("docs/PDF_LINK_BINDING_MANIFEST.json")
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    bind = subparsers.add_parser("bind")
    bind.add_argument("--allow-unbound-fixture", action="store_true")
    bind.add_argument("--check", action="store_true")
    provenance = subparsers.add_parser("provenance")
    provenance.add_argument("--check", action="store_true")
    verify = subparsers.add_parser("verify-annotations")
    verify.add_argument("--allow-unbound-fixture", action="store_true")
    return parser


def main() -> None:
    args = _parser().parse_args()
    root = args.root.resolve()
    manifest = args.manifest
    if not manifest.is_absolute():
        manifest = root / manifest
    if args.command == "bind":
        changed = bind_links(
            root,
            manifest,
            allow_unbound_fixture=args.allow_unbound_fixture,
            check=args.check,
        )
        print(json.dumps({"changed": changed, "status": "verified" if args.check else "bound"}))
    elif args.command == "provenance":
        provenance_changed = update_provenance(
            root,
            root / PDF_PROVENANCE,
            manifest,
            check=args.check,
        )
        print(
            json.dumps(
                {
                    "changed": provenance_changed,
                    "status": "verified" if args.check else "updated",
                }
            )
        )
    else:
        verify_annotations(root, manifest, allow_unbound_fixture=args.allow_unbound_fixture)
        print(json.dumps({"status": "verified"}))


if __name__ == "__main__":
    main()
