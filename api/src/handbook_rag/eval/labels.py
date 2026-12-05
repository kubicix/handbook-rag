"""The manual faithfulness label sheet: export a CSV for the owner, import the filled sheet."""

import csv
from collections.abc import Sequence
from pathlib import Path
from typing import Literal, get_args

from handbook_rag.corpus.store import CorpusStore
from handbook_rag.eval.answer_eval import AnswerRow

Label = Literal["supported", "partly", "unsupported"]
COLUMNS = ("question_id", "question", "kind", "answer_text", "cited_text", "label", "note")
_ENCODING = "utf-8-sig"  # the BOM lets Excel open the Turkish text correctly


def _cited_text(row: AnswerRow, store: CorpusStore) -> str:
    parts = []
    for clause_id in row.cited:
        clause = store.clause(row.collection, clause_id)
        if clause is not None:
            parts.append(f"[{clause_id}] {clause.text}")
    return "\n\n".join(parts)


def export_label_sheet(rows: Sequence[AnswerRow], store: CorpusStore, path: Path) -> None:
    """Write the first repeat of every question; the owner fills `label` and `note`."""
    with path.open("w", encoding=_ENCODING, newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(COLUMNS)
        for row in rows:
            if row.repeat == 1:
                writer.writerow(
                    [
                        row.question_id,
                        row.question,
                        row.kind,
                        row.answer_text,
                        _cited_text(row, store),
                        "",
                        "",
                    ]
                )


def import_labels(path: Path) -> dict[str, Label]:
    """Read a filled sheet; raises ValueError naming every bad row.

    Rows are numbered as in a spreadsheet: the header is row 1, the first question row 2.
    """
    allowed = get_args(Label)
    labels: dict[str, Label] = {}
    problems = []
    with path.open(encoding=_ENCODING, newline="") as handle:
        header = handle.readline()
        handle.seek(0)
        delimiter = ";" if header.count(";") > header.count(",") else ","  # Turkish Excel: ";"
        reader = csv.DictReader(handle, delimiter=delimiter)
        missing = [c for c in ("question_id", "label") if c not in (reader.fieldnames or [])]
        if missing:
            raise ValueError(f"{path}: column {', '.join(missing)} is missing from the header")
        for number, record in enumerate(reader, start=2):
            value = (record.get("label") or "").strip().lower()
            if value in allowed:
                labels[record["question_id"]] = value  # type: ignore[assignment]
            elif value:
                problems.append(f"row {number}: unknown label {value!r}")
            else:
                problems.append(f"row {number}: empty label")
    if problems:
        raise ValueError(f"{path}: " + "; ".join(problems) + f" (use one of {', '.join(allowed)})")
    return labels
