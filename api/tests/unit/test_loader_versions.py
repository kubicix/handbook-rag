from datetime import date
from pathlib import Path

import pytest

from handbook_rag.corpus.loader import (
    CorpusError,
    corpus_stats,
    list_collections,
    load_collection,
    load_collection_info,
)
from handbook_rag.corpus.model import Clause

FIX = Path(__file__).parents[1] / "fixtures"


def by_id(clauses: list[Clause]) -> dict[str, Clause]:
    return {c.clause_id: c for c in clauses}


def test_versioned_clause_metadata() -> None:
    c = by_id(load_collection(FIX / "versions", "ornek-sirket", "tr"))
    old, new, plain = c["egitim/2025/limit"], c["egitim/2026/limit"], c["egitim/basvuru"]
    assert (old.family, old.version) == ("egitim/limit", "2025")
    assert (old.valid_from, old.valid_to) == (date(2025, 1, 1), date(2025, 12, 31))
    assert (new.valid_from, new.valid_to) == (date(2026, 1, 1), None)
    assert old.validity_basis == "harcama tarihi"
    assert old.basis_question is not None and old.basis_question.endswith("?")
    assert (plain.family, plain.version, plain.valid_from) == ("egitim/basvuru", None, None)


def test_offsets_point_at_clause_text() -> None:
    for c in load_collection(FIX / "versions", "ornek-sirket", "tr"):
        source = (FIX / "versions" / "ornek-sirket" / c.source_path).read_text(encoding="utf-8")
        assert source[c.start : c.end].strip() == c.text


@pytest.mark.parametrize(
    "fixture, fragment",
    [
        ("lang_mismatch", "front matter lang 'en' does not match directory 'tr'"),
        ("invalid_translation_status", "translation_status 'draft' must be one of"),
        ("heading_without_id", "H2 heading without a clause ID"),
        ("no_front_matter", "missing YAML front matter"),
    ],
)
def test_loader_rejects_bad_front_matter(fixture: str, fragment: str) -> None:
    with pytest.raises(ValueError, match=fragment) as error:
        load_collection(FIX / "bad" / fixture, "ornek-sirket", "tr")
    assert isinstance(error.value, CorpusError)


def test_collection_info_and_listing() -> None:
    info = load_collection_info(FIX / "versions", "ornek-sirket")
    assert (info.id, info.kind, info.license, info.languages) == (
        "ornek-sirket",
        "fictional",
        "CC-BY-4.0",
        ["tr"],
    )
    assert info.name == "Örnek Şirket" and len(info.sample_questions) == 2
    assert list_collections(FIX / "versions") == [info]
    assert list_collections(FIX / "mini") == []


def test_corpus_stats_counts_documents_clauses_and_characters() -> None:
    clauses = load_collection(FIX / "versions", "ornek-sirket", "tr")
    assert corpus_stats(FIX / "versions") == [
        {
            "collection": "ornek-sirket",
            "lang": "tr",
            "translation_status": "original",
            "documents": 1,
            "clauses": 3,
            "characters": sum(len(c.text) for c in clauses),
        }
    ]
