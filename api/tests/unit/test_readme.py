"""Guards for README.md: section order, links, the word "production" and the numbers."""

import re
from pathlib import Path

from test_docs_claims import claim_rows

REPO = Path(__file__).resolve().parents[3]
README = REPO / "README.md"
CLAIMS = REPO / "docs" / "claims.md"

SECTIONS = [
    "What this is and is not",
    "Demo",
    "Status",
    "Quick start",
    "Try these questions",
    "Architecture",
    "How an answer is produced",
    "Decisions",
    "Evaluation",
    "Failure scenarios",
    "Measurements",
    "Observability",
    "Data and licences",
    "MCP server",
    "Limitations and next steps",
    "Repository layout",
    "Development notes",
]
DISCLAIMER = "What this is and is not"
FENCE = re.compile(r"^```.*?^```", re.M | re.S)
LINK_TARGET = re.compile(r"\]\(([^)\s]+)")
# Characters that would extend a number or a word if they flanked a match inside a Value.
EDGE = r"[\w.,/%]"


def heading(title: str) -> re.Pattern[str]:
    """Pattern of a level-2 heading with exactly this title on its own line."""
    return re.compile(rf"^## {re.escape(title)}[ \t]*$", re.M)


def section(text: str, title: str) -> str:
    """Body of the level-2 section `title`, up to the next level-2 heading."""
    m = heading(title).search(text)
    assert m, f"section {title!r} missing"
    rest = text[m.end() :]
    nxt = re.search(r"^## ", rest, re.M)
    return rest[: nxt.start()] if nxt else rest


def relative_targets(path: Path) -> list[str]:
    """Targets of [text](target) and ![alt](target) outside code blocks, as repo paths.

    Absolute URLs (scheme://, mailto:) and pure #anchor links are skipped; an #anchor
    suffix is stripped. README.md is at the repository root, so targets resolve from it.
    """
    text = FENCE.sub("", path.read_text(encoding="utf-8"))
    targets = []
    for target in LINK_TARGET.findall(text):
        if re.match(r"^[a-z][a-z0-9+.-]*:", target, re.I) or target.startswith("#"):
            continue
        targets.append(target.split("#")[0])
    return targets


def table_values(path: Path, sections: list[str]) -> list[str]:
    """Value cells of the Markdown tables in the given level-2 sections.

    Definition: in every table (consecutive lines starting with "|") inside one of the
    sections, the header row, the separator row and the first column are labels, not values.
    Every other cell is trimmed and has its backticks removed; the cells whose text then
    contains a digit are returned. Label cells name a method, metric or stage (`bm25`,
    `Hit@3`, `p50`) and so carry digits that are not measurements.
    """
    text = path.read_text(encoding="utf-8")
    values: list[str] = []
    for title in sections:
        is_header = True
        for line in section(text, title).splitlines():
            if not line.startswith("|"):
                is_header = True
                continue
            cells = [c.strip().replace("`", "") for c in line.strip().strip("|").split("|")]
            if is_header or set("".join(cells)) <= set("-: "):
                is_header = False
                continue
            values.extend(c for c in cells[1:] if re.search(r"\d", c))
    return values


def is_claimed(cell: str, claimed: set[str]) -> bool:
    """True when `cell` equals a claimed Value or occurs in one at token boundaries.

    The rule: the cell must occur verbatim inside some Value (backticks removed on both
    sides), and the occurrence must not be flanked by a letter, a digit or one of
    `.,/%`. So "77/84 (91.7%) [83.8%, 95.9%]" matches its Value, while "7", "84" or "91.7"
    cut out of a larger number do not.
    """
    pattern = re.compile(rf"(?<!{EDGE}){re.escape(cell)}(?!{EDGE})")
    return any(pattern.search(value) for value in claimed)


def test_readme_has_the_sections_in_order():
    text = README.read_text(encoding="utf-8")
    positions = []
    for s in SECTIONS:
        m = heading(s).search(text)
        assert m, f"## {s} missing"
        positions.append(m.start())
    assert positions == sorted(positions)


def test_relative_links_and_images_resolve():
    targets = relative_targets(README)
    assert targets, "no relative links found"
    for target in targets:
        assert (REPO / target).exists(), target


def test_production_only_in_the_disclaimer():
    text = README.read_text(encoding="utf-8")
    block = section(text, DISCLAIMER)
    assert not re.search(r"\bproduction\b", text.replace(block, ""), re.I)


def test_readme_numbers_come_from_the_claims_sheet():
    claimed = {value.replace("`", "") for _, value, _ in claim_rows(CLAIMS)}
    for title in ["Evaluation", "Measurements"]:
        values = table_values(README, sections=[title])
        assert values, f"no numeric table cells found in {title!r}"
        for value in values:
            assert is_claimed(value, claimed), value
