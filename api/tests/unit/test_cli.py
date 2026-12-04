from pathlib import Path

import pytest

from handbook_rag.cli import main


def test_ingest_names_the_missing_data_dir(tmp_path: Path) -> None:
    missing = tmp_path / "nope"
    with pytest.raises(SystemExit) as exc:
        main(["ingest", "--data-dir", str(missing)])
    message = str(exc.value)
    assert "Data directory not found" in message
    assert str(missing.resolve()) in message
