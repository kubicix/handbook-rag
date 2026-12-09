"""Guard for docs/claims.md: every claimed value occurs verbatim in its source file."""

import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
DOC = REPO / "docs" / "claims.md"
NOT_CLAIMED = "## Not claimed"


def claims_part(path: Path) -> str:
    """Return the part of a claims file before the "Not claimed" heading."""
    text = path.read_text(encoding="utf-8")
    assert NOT_CLAIMED in text, f"{NOT_CLAIMED!r} heading missing"
    return text.split(NOT_CLAIMED)[0]


def row_cells(line: str) -> list[str]:
    """Cells of a Markdown table row; an escaped `\\|` is a literal pipe inside a cell."""
    inner = line.strip().removeprefix("|").removesuffix("|")
    return [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", inner)]


def claim_rows(path: Path) -> list[tuple[str, str, str]]:
    """Parse the claims table of `path` into (claim, value, source) tuples."""
    table: list[list[str]] = []
    for line in claims_part(path).splitlines():
        if line.startswith("|"):
            table.append(row_cells(line))
        elif table:
            break
    assert table, "no table found"
    assert [h.lower() for h in table[0]] == ["claim", "value", "source"], table[0]
    rows = table[2:]
    assert rows, "the claims table is empty"
    for cells in rows:
        assert len(cells) == 3, f"row must have exactly three cells: {cells}"
    return [(c[0], c[1], c[2]) for c in rows]


def test_every_claimed_value_occurs_in_its_source():
    for claim, value, source in claim_rows(DOC):
        assert claim, f"empty claim for value {value!r}"
        assert value, f"{claim}: empty value"
        path = REPO / "docs" / source
        assert path.is_file(), f"{claim}: source {source} does not exist"
        text = path.read_text(encoding="utf-8")
        assert value in text, f"{claim}: {value!r} not found in {source}"


def test_claims_never_say_production():
    assert not re.search(r"\bproduction\b", DOC.read_text(encoding="utf-8"), re.I)
