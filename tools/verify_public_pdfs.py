"""Verify reviewed public PDF bytes, source identity, and passive content offline."""

from __future__ import annotations

import hashlib
import re
from collections.abc import Iterator
from pathlib import Path
from urllib.parse import unquote, urlsplit

from pypdf import PdfReader  # type: ignore[import-untyped]
from pypdf.generic import ArrayObject, DictionaryObject, IndirectObject  # type: ignore[import-untyped]

from tools.create_public_export import (
    DESIGN_PDF,
    PUBLIC_PDF_SOURCES,
    _check_pdf_provenance,
)

ROOT = Path(__file__).resolve().parents[1]
PRIVATE = re.compile(
    r"\bfile:/+|[a-z]:[/\\]+users[/\\]|[/\\]AppData[/\\]|[/\\]\.codex[/\\]"
    r"|[/\\]AgentWorkbench[/\\]|\bsk-[a-z0-9_-]{20,}",
    re.IGNORECASE,
)
UNSAFE_KEYS = {"/EmbeddedFiles", "/EF", "/AF", "/JS", "/JavaScript", "/AA", "/RichMedia"}
UNSAFE_TYPES = {"/Filespec", "/EmbeddedFile", "/FileAttachment", "/RichMedia"}


def dictionaries(node: object) -> Iterator[DictionaryObject]:
    pending = [node]
    references = set()
    while pending:
        item = pending.pop()
        if isinstance(item, IndirectObject):
            identity = (item.idnum, item.generation)
            if identity in references:
                continue
            references.add(identity)
            item = item.get_object()
        if isinstance(item, DictionaryObject):
            yield item
            pending.extend(item.values())
        elif isinstance(item, ArrayObject):
            pending.extend(item)


def check_pdf(path: Path) -> tuple[PdfReader, str]:
    pdf = PdfReader(path, strict=True)
    if pdf.is_encrypted or PRIVATE.search(str(pdf.metadata)):
        raise ValueError("PDF is encrypted or has private metadata")
    for item in dictionaries(pdf.trailer["/Root"]):
        if (
            UNSAFE_KEYS.intersection(item)
            or item.get("/Type") in UNSAFE_TYPES
            or item.get("/Subtype") in UNSAFE_TYPES
        ):
            raise ValueError("PDF contains actions, attachments, or active content")
        action = item.get("/S")
        if action in {"/Launch", "/GoToR", "/GoToE", "/SubmitForm", "/ImportData", "/JavaScript"}:
            raise ValueError("PDF contains a prohibited action")
        if "/URI" in item:
            uri = unquote(str(item["/URI"]))
            link = urlsplit(uri)
            if PRIVATE.search(uri) or not (
                (link.scheme in {"https", "http"} and link.netloc)
                or (link.scheme == "mailto" and link.path)
            ):
                raise ValueError("PDF contains a local or unapproved link")
    text = " ".join(" ".join(page.extract_text() or "" for page in pdf.pages).split())
    if not text or PRIVATE.search(text):
        raise ValueError("PDF text is missing or contains private material")
    return pdf, text


def verify(root: Path) -> dict[str, int]:
    _check_pdf_provenance(root)
    design, _ = check_pdf(root / DESIGN_PDF)
    pages = {"design_pages": len(design.pages)}
    for pdf_path, source_path in PUBLIC_PDF_SOURCES.items():
        paper, text = check_pdf(root / pdf_path)
        source = (root / source_path).read_bytes()
        digest = hashlib.sha256(source).hexdigest()
        expected_subject = (
            f"ATS whitepaper source SHA-256 {digest}"
            if source_path == "docs/whitepapers/ATS_TCI_WHITEPAPER.md"
            else f"Source SHA-256 {digest}"
        )
        if paper.metadata is None or paper.metadata.subject != expected_subject:
            raise ValueError(f"PDF source identity mismatch: {pdf_path}")
        decoded = source.decode("utf-8")
        author = re.search(r"(?m)^\*\*Author:\*\* (.+?)(?:  )?$", decoded)
        headings = re.findall(r"(?m)^#{1,4} (.+)$", decoded)
        if (
            not author
            or paper.metadata.author.strip() != author[1]
            or author[1] not in text
            or not all(heading in text for heading in headings)
        ):
            raise ValueError(f"PDF is missing current authorship or sections: {pdf_path}")
        pages[f"{Path(pdf_path).stem}_pages"] = len(paper.pages)
    return pages


if __name__ == "__main__":
    print(verify(ROOT))
