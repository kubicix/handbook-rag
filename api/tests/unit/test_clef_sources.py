import json
from pathlib import Path

import pytest

from handbook_rag.corpus.clef_import import verify_sources
from handbook_rag.corpus.loader import _paragraphs, _title_and_body, doc_slug, load_collection
from handbook_rag.corpus.model import Clause
from handbook_rag.corpus.validate import validate_collection

DATA = Path(__file__).parents[3] / "data" / "collections"
COMMIT = "a9a576eb7362d76a5435de69b83bdb650bd86e90"
CLEF_EN = DATA / "clef" / "en"


def by_id(clauses: list[Clause]) -> dict[str, Clause]:
    return {c.clause_id: c for c in clauses}


def test_sources_are_intact_and_complete() -> None:
    assert verify_sources(DATA) == []
    manifest = json.loads((DATA / "clef" / "SOURCES.json").read_text(encoding="utf-8"))
    assert manifest["commit"] == COMMIT
    assert manifest["license"] == "CC0-1.0" and len(manifest["files"]) == 38


def test_clef_collection_validates() -> None:
    assert validate_collection(DATA, "clef") == []


@pytest.mark.parametrize(
    ("stem", "slug"),
    [
        ("Complaint Policy", "complaint-policy"),
        ("At-Will Employment", "at-will-employment"),
        ("  One on Ones!  ", "one-on-ones"),
    ],
)
def test_doc_slug(stem: str, slug: str) -> None:
    assert doc_slug(stem) == slug


def test_every_english_clause_points_into_its_file() -> None:
    clauses = load_collection(DATA, "clef", "en")
    assert len(clauses) > 38
    assert len({c.clause_id for c in clauses}) == len(clauses)
    for c in clauses:
        file_text = (DATA / "clef" / c.source_path).read_text(encoding="utf-8")
        assert file_text[c.start : c.end] == c.text, c.clause_id
        assert c.text and c.text == c.text.strip(), c.clause_id
        assert c.lang == "en" and c.translation_status == "original"
        assert c.license == "CC0-1.0" and c.source_commit == COMMIT
        assert c.family == c.clause_id and c.version is None
        assert c.source_path.startswith("en/") and c.doc_id == doc_slug(Path(c.source_path).stem)


def test_unlisted_files_get_numbered_clause_ids() -> None:
    c = by_id(load_collection(DATA, "clef", "en"))
    assert c["complaint-policy/p1"].doc_title == "Complaint Policy"
    assert c["complaint-policy/p1"].doc_id == "complaint-policy"
    assert "safe work environment" in c["complaint-policy/p1"].text


def test_pilot_sidecar_clauses() -> None:
    c = by_id(load_collection(DATA, "clef", "en"))
    assert "15 days" in c["vacation-sick/vacation"].text
    assert "at least a week" in c["vacation-sick/vacation"].text
    assert "1.25" in c["vacation-sick/vacation"].text
    assert "30 hours" in c["vacation-sick/sick-leave"].text
    assert "payroll system" in c["vacation-sick/reporting"].text
    assert "chronic" in c["vacation-sick/chronic-illness"].text
    assert c["vacation-sick/vacation"].doc_title == "Vacation and Sick Leave"
    assert c["vacation-sick/vacation"].license == "CC0-1.0"
    assert c["vacation-sick/vacation"].source_commit is not None
    assert c["vacation-sick/vacation"].source_commit.startswith("a9a576eb")
    assert c["vacation-sick/vacation"].translation_status == "original"
    assert (
        c["vacation-sick/vacation"].source_path
        == "en/Benefits and Perks/Vacation and Sick Leave.md"
    )
    assert c["new-parent-leave/entitlement"].text.startswith("Clef offers 12 weeks")
    assert "sabbatical" in c["new-parent-leave/accrual"].text
    assert "$120k" in c["salary-equity/rubric"].text
    assert "41,963" in c["salary-equity/equity-grant"].text
    assert "$5,000 referral bonus" in c["referral-bonuses/bonus"].text
    assert "$4,000" in c["continuing-education/learning-budget"].text
    assert "at least 7 days" in c["working-remotely/extended-notice"].text


REVIEWED_FILES = {
    "Benefits and Perks/Vacation and Sick Leave.md": "vacation-sick/",
    "Benefits and Perks/New Parent Leave.md": "new-parent-leave/",
    "Employment Policies/Salary and Equity Compensation.md": "salary-equity/",
    "Benefits and Perks/Referral Bonuses.md": "referral-bonuses/",
    "Benefits and Perks/Continuing Education.md": "continuing-education/",
    "Employment Policies/Working Remotely.md": "working-remotely/",
}


def test_reviewed_clauses_cover_every_paragraph_and_stay_short() -> None:
    clauses = load_collection(DATA, "clef", "en")
    for name, prefix in REVIEWED_FILES.items():
        mine = [c for c in clauses if c.source_path == f"en/{name}"]
        assert mine and all(c.clause_id.startswith(prefix) for c in mine), name
        assert all(len(c.text) <= 1200 for c in mine), name
        text = (CLEF_EN / name).read_text(encoding="utf-8")
        _, body = _title_and_body(text, name)
        for start, end in _paragraphs(text, body):
            if text[start:end].lstrip().startswith("#"):
                continue
            assert any(c.start <= start and end <= c.end for c in mine), (name, text[start:end])
