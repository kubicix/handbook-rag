from pathlib import Path

import pytest
from answer_fixtures import FakeStore, fill, make_rows

from handbook_rag.eval.labels import export_label_sheet, import_labels


def test_labels_round_trip_and_reject_bad_values(tmp_path: Path) -> None:
    sheet = tmp_path / "l.csv"
    export_label_sheet(make_rows(2), FakeStore(), sheet)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match="row 2"):
        import_labels(sheet)  # labels are still empty
    fill(sheet, ["supported", "partly"])
    assert list(import_labels(sheet).values()) == ["supported", "partly"]
    fill(sheet, ["supported", "mostly"])
    with pytest.raises(ValueError, match="row 3.*mostly"):
        import_labels(sheet)


def test_sheet_keeps_turkish_text_and_repeat_one_only(tmp_path: Path) -> None:
    rows = make_rows(1)
    rows.append(rows[0].model_copy(update={"repeat": 2}))
    sheet = tmp_path / "l.csv"
    export_label_sheet(rows, FakeStore(), sheet)  # type: ignore[arg-type]
    text = sheet.read_text(encoding="utf-8-sig")
    assert text.splitlines()[0] == "question_id,question,kind,answer_text,cited_text,label,note"
    assert "Belgelerim" in text and "Metin bordro/erisim" in text
    assert len(text.strip().splitlines()) == 2


def test_labels_are_case_and_space_tolerant(tmp_path: Path) -> None:
    sheet = tmp_path / "l.csv"
    export_label_sheet(make_rows(1), FakeStore(), sheet)  # type: ignore[arg-type]
    fill(sheet, [" Supported "])
    assert import_labels(sheet) == {"os-test-001": "supported"}


def test_semicolon_sheet_from_turkish_excel(tmp_path: Path) -> None:
    sheet = tmp_path / "l.csv"
    sheet.write_text(
        "question_id;question;kind;answer_text;cited_text;label;note\n"
        "os-test-001;Soru, ve virgül;answer;Cevap;Metin;supported;\n",
        encoding="utf-8-sig",
    )
    assert import_labels(sheet) == {"os-test-001": "supported"}


def test_missing_column_is_named(tmp_path: Path) -> None:
    sheet = tmp_path / "l.csv"
    sheet.write_text("question_id,question\nos-test-001,x\n", encoding="utf-8-sig")
    with pytest.raises(ValueError, match="label"):
        import_labels(sheet)
