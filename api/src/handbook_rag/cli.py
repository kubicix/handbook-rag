import argparse
import asyncio
from pathlib import Path
from typing import Literal, cast

from handbook_rag.config import Settings, get_settings
from handbook_rag.corpus.loader import chunk, load_collection
from handbook_rag.corpus.model import Clause
from handbook_rag.index.es import make_es
from handbook_rag.index.indexer import build_index
from handbook_rag.index.mappings import index_name
from handbook_rag.llm.factory import make_clients

CHUNKERS = ("clause", "fixed")


def _load_all(data_dir: Path, lang: str) -> list[Clause]:
    """Load every collection under data_dir that has a directory for the language."""
    collections = sorted(p.name for p in data_dir.iterdir() if (p / lang).is_dir())
    return [c for cid in collections for c in load_collection(data_dir, cid, lang)]


async def ingest(settings: Settings, *, lang: str = "tr", chunker: str = "clause") -> int:
    """Index every collection of one language into one index; return the passage count."""
    if chunker not in CHUNKERS:
        raise ValueError(f"unknown chunker {chunker!r}")
    _, embedder = make_clients(settings)
    passages = chunk(_load_all(settings.data_dir, lang), cast(Literal["clause", "fixed"], chunker))
    es = make_es(settings)
    try:
        return await build_index(es, embedder, passages, index_name(lang, chunker, embedder.slug))
    finally:
        await es.close()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="handbook-rag")
    commands = parser.add_subparsers(dest="command", required=True)
    ingest_cmd = commands.add_parser("ingest", help="Build the passage index for one language.")
    ingest_cmd.add_argument("--lang", choices=("tr", "en"), default="tr")
    ingest_cmd.add_argument("--chunker", choices=CHUNKERS, default="clause")
    ingest_cmd.add_argument("--data-dir", type=Path, help="Overrides DATA_DIR.")
    args = parser.parse_args(argv)

    settings = get_settings()
    if args.data_dir is not None:
        settings = settings.model_copy(update={"data_dir": args.data_dir})
    if not settings.data_dir.is_dir():
        raise SystemExit(
            f"Data directory not found: {settings.data_dir.resolve()}. "
            "DATA_DIR is relative to the working directory; set DATA_DIR or pass --data-dir."
        )
    count = asyncio.run(ingest(settings, lang=args.lang, chunker=args.chunker))
    print(f"Indexed {count} passages.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
