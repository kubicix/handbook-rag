import shutil
from pathlib import Path

import pytest

from handbook_rag.cli import ingest
from handbook_rag.config import Settings

REAL = Path(__file__).parents[3] / "data" / "collections" / "ornek-sirket"


async def test_ingest_names_the_clashing_passage_and_both_collections(tmp_path: Path) -> None:
    for cid in ("alfa", "beta"):
        shutil.copytree(REAL / "tr", tmp_path / cid / "tr")
        for md in (tmp_path / cid / "tr").rglob("*.md"):
            body = md.read_text(encoding="utf-8").replace(
                "collection: ornek-sirket", f"collection: {cid}"
            )
            md.write_text(body, encoding="utf-8")
        text = (REAL / "collection.yaml").read_text(encoding="utf-8")
        text = text.replace("id: ornek-sirket", f"id: {cid}")
        (tmp_path / cid / "collection.yaml").write_text(text, encoding="utf-8")
    settings = Settings(_env_file=None, llm_provider="stub", data_dir=tmp_path)
    with pytest.raises(ValueError, match=r"bordro/erisim.*alfa.*beta"):
        await ingest(settings, lang="tr", chunker="clause")
