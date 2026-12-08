"""Guard for docs/testing.md: every failure scenario names a test that exists."""

import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
DOC = REPO / "docs" / "testing.md"
LINK = re.compile(r"^\[([^\]]+)\]\(([^)]+)\)$")
LEVELS = {"unit", "integration", "browser"}


def rows() -> list[dict[str, str]]:
    """Parse the first Markdown table of docs/testing.md into dicts keyed by header."""
    table: list[list[str]] = []
    for line in DOC.read_text(encoding="utf-8").splitlines():
        if line.startswith("|"):
            table.append([c.strip() for c in line.strip().strip("|").split("|")])
        elif table:
            break
    header = [h.lower() for h in table[0]]
    assert header == ["scenario", "test", "level", "file"], header
    return [dict(zip(header, cells, strict=True)) for cells in table[2:]]


def resolve(cell: str) -> tuple[str, Path]:
    """Return the link text and the file its target points to, relative to docs/."""
    m = LINK.match(cell)
    assert m, f"File cell is not a Markdown link: {cell!r}"
    text, target = m.groups()
    assert target.startswith("../"), target
    assert text == target[3:], f"link text {text!r} must equal target {target!r} without '../'"
    return text, (DOC.parent / target).resolve()


def test_every_design_scenario_has_a_row():
    rs = rows()
    assert len({r["scenario"] for r in rs}) >= 14
    assert len(rs) >= 14


def test_levels_are_known_and_match_the_file_location():
    for r in rows():
        assert r["level"] in LEVELS, r
        text, _ = resolve(r["file"])
        expected = (
            "browser"
            if text.startswith("web/e2e/")
            else "integration"
            if text.startswith("api/tests/integration/")
            else "unit"
        )
        assert r["level"] == expected, r


def test_every_named_test_exists_in_the_named_file():
    for r in rows():
        _, path = resolve(r["file"])
        source = path.read_text(encoding="utf-8")
        name = r["test"].strip("`")
        assert name, r
        quoted = "|".join(re.escape(q + name + q) for q in ("'", '"'))
        pattern = rf"(?:def {re.escape(name)}\(|\b(?:test|it)\((?:{quoted})\s*,)"
        assert re.search(pattern, source), r
