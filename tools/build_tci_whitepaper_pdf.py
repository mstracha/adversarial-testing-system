"""Render the tracked TCI whitepaper without active links or external resources."""

from __future__ import annotations

import argparse
import hashlib
import re
from collections.abc import Iterator
from pathlib import Path
from textwrap import wrap
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "docs/whitepapers/ATS_TCI_WHITEPAPER.md"
OUTPUT = ROOT / "output/pdf/ats-tci-whitepaper.pdf"
INLINE = re.compile(
    r"\[([^\]\n]+)\]\(([^\n)]*)\)|\*\*([^*\n]+)\*\*|\x60([^\x60\n]+)\x60"
)


def print_markup(text: str) -> str:
    parts = []
    cursor = 0
    for match in INLINE.finditer(text):
        parts.append(escape(text[cursor : match.start()]))
        if match[1] is not None:
            label = escape(match[1])
            target = match[2]
            if target.startswith(("https://", "http://", "mailto:")):
                parts.append(f'<link href="{escape(target)}">{label}</link>')
            else:
                parts.append(label)
        elif match[3] is not None:
            parts.append(f"<b>{escape(match[3])}</b>")
        else:
            parts.append(f'<font name="Courier" size="8.5">{escape(match[4])}</font>')
        cursor = match.end()
    parts.append(escape(text[cursor:]))
    return "".join(parts)


def blocks(markdown: str) -> Iterator[tuple[str, list[str]]]:
    paragraph: list[str] = []
    fence: list[str] | None = None
    table: list[str] = []
    for line in markdown.splitlines() + [""]:
        if fence is not None:
            if line.startswith("\x60\x60\x60"):
                yield "code", fence
                fence = None
            else:
                fence.append(line)
            continue
        if table and not line.startswith("|"):
            yield "table", table
            table = []
        page_break = line == "<!-- PDF_PAGE_BREAK -->"
        html_comment = line.startswith("<!--") and line.endswith("-->")
        special = re.match(r"^(#{1,4}) (.+)$", line)
        bullet = re.match(r"^(?:- |\d+\. )", line)
        if paragraph and (
            not line
            or page_break
            or html_comment
            or special
            or bullet
            or line.startswith(("\x60\x60\x60", "|"))
        ):
            yield "body", paragraph
            paragraph = []
        if page_break:
            yield "pagebreak", []
        elif html_comment:
            continue
        elif special:
            yield f"h{len(special[1])}", [special[2]]
        elif bullet:
            # Keep wrapped list-item continuation lines in the same paragraph.
            # Emitting the marker line immediately creates a false blank line
            # before the item's remaining text.
            paragraph.append(line)
        elif line.startswith("\x60\x60\x60"):
            fence = []
        elif line.startswith("|"):
            table.append(line)
        elif line:
            paragraph.append(line)
    if fence is not None:
        raise ValueError("unclosed Markdown fence")


def render(source_path: Path, destination: Path, footer_label: str) -> None:
    from reportlab.lib import colors  # type: ignore[import-untyped]
    from reportlab.lib.enums import TA_LEFT  # type: ignore[import-untyped]
    from reportlab.lib.pagesizes import A4  # type: ignore[import-untyped]
    from reportlab.lib.styles import ParagraphStyle  # type: ignore[import-untyped]
    from reportlab.platypus import (  # type: ignore[import-untyped]
        KeepTogether,
        PageBreak,
        Paragraph,
        SimpleDocTemplate,
        Spacer,
        Table,
        TableStyle,
        XPreformatted,
    )

    source = source_path.read_bytes()
    decoded = source.decode("utf-8")
    title = re.search(r"(?m)^# (.+)$", decoded)
    author = re.search(r"(?m)^\*\*Author:\*\* (.+)$", decoded)
    if not title or not author:
        raise ValueError("whitepaper title or author missing")
    body = ParagraphStyle(
        "body",
        fontName="Times-Roman",
        fontSize=11,
        leading=14.7,
        alignment=TA_LEFT,
        spaceAfter=7,
        textColor=colors.HexColor("#202936"),
    )
    heading = ParagraphStyle(
        "heading",
        parent=body,
        fontName="Helvetica-Bold",
        textColor=colors.HexColor("#142e46"),
        spaceBefore=12,
        spaceAfter=7,
        keepWithNext=True,
    )
    code = ParagraphStyle(
        "code",
        parent=body,
        fontName="Courier",
        fontSize=8.5,
        leading=12.5,
        leftIndent=12,
    )
    bullet_body = ParagraphStyle(
        "bullet-body",
        parent=body,
        fontSize=10.5,
        leading=14,
        leftIndent=18,
        bulletIndent=8,
        bulletFontSize=8,
        bulletOffsetY=-1,
        spaceAfter=3,
    )
    numbered_body = ParagraphStyle(
        "numbered-body",
        parent=body,
        spaceAfter=3,
    )
    list_title = ParagraphStyle(
        "list-title",
        parent=body,
        fontSize=10.5,
        leading=14,
        leftIndent=14,
        # Hang only the numeric marker. At this font size, "2. " is 10.5 pt,
        # so the title text aligns with the description's 14 pt left indent.
        firstLineIndent=-10.5,
        spaceAfter=2,
    )
    list_description = ParagraphStyle(
        "list-description",
        parent=body,
        fontSize=10.5,
        leading=14,
        leftIndent=14,
        spaceAfter=2,
    )
    list_metadata = ParagraphStyle(
        "list-metadata",
        parent=body,
        fontSize=10.5,
        leading=14,
        leftIndent=28,
        spaceAfter=0,
    )
    cell = ParagraphStyle("cell", parent=body, fontSize=9.5, leading=12, spaceAfter=0)
    story = []
    for kind, lines in blocks(decoded):
        if kind == "pagebreak":
            story.append(PageBreak())
        elif kind.startswith("h"):
            size = {"h1": 26, "h2": 16, "h3": 12, "h4": 11}[kind]
            style = ParagraphStyle(kind, parent=heading, fontSize=size, leading=size * 1.18)
            story.append(Paragraph(print_markup(lines[0]), style))
        elif kind == "table":
            records = [line.strip("|").split("|") for line in lines]
            if len(records) < 3 or len({len(row) for row in records}) != 1:
                raise ValueError("unsupported whitepaper table")
            visible = [records[0], *records[2:]]
            data = [
                [Paragraph(print_markup(value.strip()), cell) for value in row] for row in visible
            ]
            column_count = len(data[0])
            if column_count == 2:
                proportions = [0.31, 0.69]
            elif column_count == 3:
                proportions = [0.24, 0.30, 0.46]
            else:
                proportions = [1 / column_count] * column_count
            table = Table(data, [474 * part for part in proportions], repeatRows=1, hAlign="LEFT")
            table.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#dce9f3")),
                        (
                            "ROWBACKGROUNDS",
                            (0, 1),
                            (-1, -1),
                            [colors.white, colors.HexColor("#f5f8fb")],
                        ),
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                        ("TOPPADDING", (0, 0), (-1, -1), 5),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                    ]
                )
            )
            story.extend((table, Spacer(1, 10)))
        elif kind == "code":
            wrapped = [
                part for line in lines for part in wrap(line, 88, subsequent_indent="  ") or [""]
            ]
            story.append(XPreformatted(escape("\n".join(wrapped)), code))
        else:
            numbered_breaks = re.match(r"^\d+\. ", lines[0]) and any(
                line.endswith(("  ", "\\")) for line in lines
            )
            if numbered_breaks:
                segments = []
                current = []
                for line in lines:
                    hard_break = line.endswith(("  ", "\\"))
                    value = line.rstrip()
                    if value.endswith("\\"):
                        value = value[:-1].rstrip()
                    current.append(value.strip())
                    if hard_break:
                        segments.append(" ".join(current))
                        current = []
                if current:
                    segments.append(" ".join(current))

                item = []
                for index, segment in enumerate(segments):
                    if index == 0:
                        style = list_title
                    elif re.match(
                        r"^(?:ATS|TCI|Cached ATS) Source:|^Rendered PDF:",
                        segment,
                    ):
                        style = list_metadata
                    else:
                        style = list_description
                    item.append(Paragraph(print_markup(segment), style))
                item.append(Spacer(1, 14))
                story.append(KeepTogether(item))
                continue

            # Preserve authored hard line breaks and otherwise wrap prose continuously.
            rendered_lines = []
            for line in lines:
                hard_break = line.endswith(("  ", "\\")) or line.startswith("**Author:**")
                value = line.rstrip()
                if value.endswith("\\"):
                    value = value[:-1].rstrip()
                rendered_lines.append(
                    print_markup(value) + ("<br/>" if hard_break else "")
                )
            text = " ".join(rendered_lines)
            if lines[0].startswith("- "):
                text = text[2:]
                paragraph = Paragraph(text, bullet_body, bulletText="•")
            else:
                paragraph = Paragraph(text, body)
            if re.match(r"^\d+\. ", lines[0]):
                story.append(KeepTogether([Paragraph(text, numbered_body)]))
            else:
                story.append(paragraph)

    subject_prefix = (
        "ATS whitepaper source SHA-256"
        if source_path.resolve() == SOURCE.resolve()
        else "Source SHA-256"
    )
    report = SimpleDocTemplate(
        str(destination),
        pagesize=A4,
        leftMargin=59,
        rightMargin=59,
        topMargin=54,
        bottomMargin=56,
        title=title[1],
        author=author[1],
        creator="ATS publication renderer",
        subject=f"{subject_prefix} {hashlib.sha256(source).hexdigest()}",
        invariant=1,
    )

    def footer(canvas, document):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor("#516579"))
        canvas.drawString(59, 31, footer_label)
        canvas.drawRightString(A4[0] - 59, 31, str(document.page))
        canvas.restoreState()

    report.build(story, onFirstPage=footer, onLaterPages=footer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=SOURCE)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument(
        "--footer",
        default="Adversarial Testing System  /  Technical whitepaper",
    )
    arguments = parser.parse_args()
    arguments.output.parent.mkdir(parents=True, exist_ok=True)
    render(arguments.source, arguments.output, arguments.footer)
