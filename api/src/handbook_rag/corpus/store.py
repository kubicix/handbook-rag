from pathlib import Path

from handbook_rag.corpus.loader import list_collections, load_collection
from handbook_rag.corpus.model import Clause, CollectionInfo


class CorpusStore:
    """Every clause of every collection and language, loaded once for the clause endpoint."""

    def __init__(self, root: Path) -> None:
        self._infos = list_collections(root)
        self._clauses: dict[tuple[str, str], dict[str, Clause]] = {}
        for info in self._infos:
            for lang in info.languages:
                if (root / info.id / lang).is_dir():
                    clauses = load_collection(root, info.id, lang)
                    self._clauses[(info.id, lang)] = {c.clause_id: c for c in clauses}

    def collections(self) -> list[CollectionInfo]:
        return list(self._infos)

    def clause(self, collection_id: str, clause_id: str, lang: str = "tr") -> Clause | None:
        return self._clauses.get((collection_id, lang), {}).get(clause_id)

    def document(self, collection_id: str, doc_id: str, lang: str = "tr") -> list[Clause]:
        """The clauses of one document in file order."""
        by_id = self._clauses.get((collection_id, lang), {})
        return [c for c in by_id.values() if c.doc_id == doc_id]

    def clause_ids(self, collection_id: str, lang: str = "tr") -> set[str]:
        return set(self._clauses.get((collection_id, lang), {}))

    def has_collection(self, collection_id: str) -> bool:
        return any(info.id == collection_id for info in self._infos)
