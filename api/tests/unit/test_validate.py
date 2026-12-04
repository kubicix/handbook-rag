from pathlib import Path

import pytest

from handbook_rag.corpus.validate import validate_collection

FIX = Path(__file__).parents[1] / "fixtures"


@pytest.mark.parametrize(
    "fixture, fragment",
    [
        ("duplicate_id", "duplicate clause id bordro/erisim"),
        ("orphan_front_matter", "front matter names egitim/2027/limit but no heading has it"),
        ("overlapping_versions", "egitim/limit: validity intervals overlap"),
        ("single_version", "egitim/limit: a versioned family needs at least two versions"),
        ("missing_basis", "egitim/2025/limit: validity_basis and basis_question are required"),
        ("missing_banner", "first body line must be 'Örnek Şirket · kurgusal politika'"),
        ("empty_clause", "bordro/erisim: clause text is empty"),
        ("long_clause", "bordro/erisim: clause text exceeds 1500 characters"),
        ("lang_mismatch", "front matter lang 'en' does not match directory 'tr'"),
        ("catalog_mismatch", "catalog.yaml and documents differ"),
        # Inputs on which the loader raises: validation reports them instead.
        ("invalid_translation_status", "translation_status 'draft' must be one of"),
        ("heading_without_id", "H2 heading without a clause ID"),
        ("no_front_matter", "missing YAML front matter"),
    ],
)
def test_validation_reports(fixture: str, fragment: str) -> None:
    errors = validate_collection(FIX / "bad" / fixture, "ornek-sirket")
    assert any(fragment in e for e in errors), errors


@pytest.mark.parametrize(
    "fixture, prefix",
    [
        ("duplicate_id", "tr/bordro.md: "),
        ("orphan_front_matter", "tr/egitim.md: "),
        ("overlapping_versions", "tr/egitim.md: "),
        ("lang_mismatch", "tr/bordro.md: "),
        ("no_front_matter", "tr/bordro.md: "),
        ("catalog_mismatch", "catalog.yaml: "),
    ],
)
def test_messages_start_with_the_file_relative_to_the_collection_root(
    fixture: str, prefix: str
) -> None:
    errors = validate_collection(FIX / "bad" / fixture, "ornek-sirket")
    assert errors and all(e.startswith(prefix) for e in errors), errors


def test_valid_fixture_has_no_errors() -> None:
    assert validate_collection(FIX / "versions", "ornek-sirket") == []


def test_unreadable_collection_yaml_is_reported(tmp_path: Path) -> None:
    (tmp_path / "x").mkdir()
    (tmp_path / "x" / "collection.yaml").write_text("id: y\n", encoding="utf-8")
    errors = validate_collection(tmp_path, "x")
    assert errors and errors[0].startswith("collection.yaml: ")
