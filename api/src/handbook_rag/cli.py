import argparse
import asyncio
import sys
from pathlib import Path
from typing import Literal, cast

from handbook_rag.config import Settings, get_settings
from handbook_rag.corpus.chunking import chunk
from handbook_rag.corpus.clef_import import import_clef
from handbook_rag.corpus.loader import collection_ids, corpus_stats, load_collection
from handbook_rag.corpus.model import Clause
from handbook_rag.corpus.validate import validate_collection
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


def corpus_validate(data_dir: Path) -> int:
    """Validate every collection under data_dir; print one line per error; return the exit code."""
    ids = collection_ids(data_dir)
    if not ids:
        print(f"No collection.yaml found under {data_dir.resolve()}.")
        return 1
    errors = [f"{cid}/{e}" for cid in ids for e in validate_collection(data_dir, cid)]
    if errors:
        print(*errors, sep="\n")
        return 1
    clauses = sum(row["clauses"] for row in corpus_stats(data_dir))
    noun = "collection" if len(ids) == 1 else "collections"
    print(f"OK: {len(ids)} {noun}, {clauses} clauses")
    return 0


def corpus_stats_md(data_dir: Path) -> str:
    """Render corpus_stats as a Markdown table."""
    columns = ("collection", "lang", "translation_status", "documents", "clauses", "characters")
    numeric = ("documents", "clauses", "characters")
    lines = [
        "| " + " | ".join(columns) + " |",
        "| " + " | ".join("---:" if c in numeric else "---" for c in columns) + " |",
    ]
    lines += [
        "| " + " | ".join(str(row[c]) for c in columns) + " |" for row in corpus_stats(data_dir)
    ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="handbook-rag")
    commands = parser.add_subparsers(dest="command", required=True)
    ingest_cmd = commands.add_parser("ingest", help="Build the passage index for one language.")
    ingest_cmd.add_argument("--lang", choices=("tr", "en"), default="tr")
    ingest_cmd.add_argument("--chunker", choices=CHUNKERS, default="clause")
    ingest_cmd.add_argument("--data-dir", type=Path, help="Overrides DATA_DIR.")
    corpus_cmd = commands.add_parser("corpus", help="Check and describe the corpus.")
    corpus_commands = corpus_cmd.add_subparsers(dest="corpus_command", required=True)
    validate_cmd = corpus_commands.add_parser("validate", help="Validate every collection.")
    validate_cmd.add_argument("--data-dir", type=Path, help="Overrides DATA_DIR.")
    stats_cmd = corpus_commands.add_parser("stats", help="Count documents, clauses, characters.")
    stats_cmd.add_argument("--format", choices=("md",), default="md")
    stats_cmd.add_argument("--data-dir", type=Path, help="Overrides DATA_DIR.")
    import_cmd = corpus_commands.add_parser("import-clef", help="Download the Clef handbook.")
    import_cmd.add_argument("--commit", required=True, help="Commit of github.com/clef/handbook.")
    import_cmd.add_argument("--data-dir", type=Path, help="Overrides DATA_DIR.")
    args = parser.parse_args(argv)
    reconfigure = getattr(sys.stdout, "reconfigure", None)
    if reconfigure is not None:
        reconfigure(encoding="utf-8")  # Turkish messages must not depend on the console codepage

    settings = get_settings()
    if args.data_dir is not None:
        settings = settings.model_copy(update={"data_dir": args.data_dir})
    if not settings.data_dir.is_dir():
        raise SystemExit(
            f"Data directory not found: {settings.data_dir.resolve()}. "
            "DATA_DIR is relative to the working directory; set DATA_DIR or pass --data-dir."
        )
    if args.command == "corpus":
        if args.corpus_command == "validate":
            return corpus_validate(settings.data_dir)
        if args.corpus_command == "import-clef":
            count = asyncio.run(import_clef(settings.data_dir, args.commit))
            print(f"imported {count} files")
            return 0
        print(corpus_stats_md(settings.data_dir))
        return 0
    count = asyncio.run(ingest(settings, lang=args.lang, chunker=args.chunker))
    print(f"Indexed {count} passages.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
