import shutil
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


def _copy_versions(tmp_path: Path, languages: str) -> Path:
    root = tmp_path / "root"
    shutil.copytree(FIX / "versions", root)
    collection_yaml = root / "ornek-sirket" / "collection.yaml"
    text = collection_yaml.read_text(encoding="utf-8")
    collection_yaml.write_text(text.replace("languages: [tr]", languages), encoding="utf-8")
    return root


def test_language_listed_without_directory_is_skipped(tmp_path: Path) -> None:
    root = _copy_versions(tmp_path, "languages: [tr, en]")
    assert validate_collection(root, "ornek-sirket") == []


@pytest.mark.parametrize("valid_from", ["2025-13-45", '"2025-13-45"'])
def test_bad_date_in_other_language_is_a_message(tmp_path: Path, valid_from: str) -> None:
    root = _copy_versions(tmp_path, "languages: [tr, en]")
    en = root / "ornek-sirket" / "en"
    en.mkdir()
    (en / "doc.md").write_text(
        "---\ncollection: ornek-sirket\ndoc_id: doc\ntitle: Doc\nlang: en\nlicense: CC0-1.0\n"
        f"translation_status: original\nclauses:\n  doc/a:\n    valid_from: {valid_from}\n---\n"
        "## A {#doc/a}\n\nText.\n",
        encoding="utf-8",
    )
    errors = validate_collection(root, "ornek-sirket")
    assert len(errors) == 1 and errors[0].startswith("en/"), errors


def test_bad_date_in_collection_yaml_is_a_message(tmp_path: Path) -> None:
    root = _copy_versions(tmp_path, "languages: [tr]")
    collection_yaml = root / "ornek-sirket" / "collection.yaml"
    collection_yaml.write_text("id: ornek-sirket\nname: 2025-13-45\n", encoding="utf-8")
    errors = validate_collection(root, "ornek-sirket")
    assert len(errors) == 1 and errors[0].startswith("collection.yaml: "), errors


def test_duplicate_id_across_two_files_names_both_files_and_no_self_overlap() -> None:
    errors = validate_collection(FIX / "bad" / "duplicate_id_two_files", "ornek-sirket")
    assert errors == [
        "tr/egitim2.md: duplicate clause id egitim/2026/limit (also in tr/egitim.md)"
    ], errors
