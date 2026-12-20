from tools.build_tci_whitepaper_pdf import blocks, print_markup


def test_inline_code_uses_compact_monospace_type() -> None:
    assert print_markup("Source: `docs/source.md`") == (
        'Source: <font name="Courier" size="8.5">docs/source.md</font>'
    )


def test_external_links_remain_clickable_and_relative_links_render_as_text() -> None:
    assert print_markup(
        "[Upstream](https://example.com/project) and [local](docs/source.md)"
    ) == (
        '<link href="https://example.com/project">Upstream</link> and local'
    )


def test_wrapped_list_item_stays_in_one_rendered_paragraph() -> None:
    source = """1. Header - introduction
to the same item on its second line
and its third line.

2. Next header - introduction
with one continuation line.
"""

    assert list(blocks(source)) == [
        (
            "body",
            [
                "1. Header - introduction",
                "to the same item on its second line",
                "and its third line.",
            ],
        ),
        (
            "body",
            [
                "2. Next header - introduction",
                "with one continuation line.",
            ],
        ),
    ]


def test_explicit_list_breaks_are_preserved() -> None:
    source = """1. **Title** \\
   Description. \\
   Source: `docs/source.md` \\
   Rendered PDF: `output/document.pdf`.
"""

    assert list(blocks(source)) == [
        (
            "body",
            [
                "1. **Title** \\",
                "   Description. \\",
                "   Source: `docs/source.md` \\",
                "   Rendered PDF: `output/document.pdf`.",
            ],
        ),
    ]


def test_explicit_pdf_page_break_is_not_rendered_as_text() -> None:
    source = """Before.

<!-- PDF_PAGE_BREAK -->

After.
"""

    assert list(blocks(source)) == [
        ("body", ["Before."]),
        ("pagebreak", []),
        ("body", ["After."]),
    ]


def test_standalone_html_control_comments_are_not_rendered_as_text() -> None:
    source = """Before.

<!-- PDF_RELEASE_LINKS:START -->

## Immutable Release Links

<!-- PDF_RELEASE_LINKS:END -->

After.
"""

    assert list(blocks(source)) == [
        ("body", ["Before."]),
        ("h2", ["Immutable Release Links"]),
        ("body", ["After."]),
    ]
