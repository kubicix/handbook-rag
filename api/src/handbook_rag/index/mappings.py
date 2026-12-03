from typing import Any, Literal


def index_name(lang: str, chunker: str, embedder_slug: str) -> str:
    return f"hb-{lang}-{chunker}-{embedder_slug}"


def _settings(lang: Literal["tr", "en"]) -> dict[str, Any]:
    if lang == "en":
        return {}
    return {
        "analysis": {
            "char_filter": {
                "thousands": {
                    "type": "pattern_replace",
                    "pattern": r"(?<=\d)\.(?=\d{3}(\D|$))",
                    "replacement": "",
                }
            },
            "filter": {
                "tr_apostrophe": {"type": "apostrophe"},
                "tr_lowercase": {"type": "lowercase", "language": "turkish"},
                "tr_stop": {"type": "stop", "stopwords": "_turkish_"},
                "tr_stemmer": {"type": "stemmer", "language": "turkish"},
            },
            "analyzer": {
                "tr_policy": {
                    "type": "custom",
                    "char_filter": ["thousands"],
                    "tokenizer": "standard",
                    "filter": ["tr_apostrophe", "tr_lowercase", "tr_stop", "tr_stemmer"],
                },
                "tr_folded": {
                    "type": "custom",
                    "char_filter": ["thousands"],
                    "tokenizer": "standard",
                    "filter": [
                        "tr_apostrophe",
                        "tr_lowercase",
                        "tr_stop",
                        "tr_stemmer",
                        "asciifolding",
                    ],
                },
            },
        }
    }


def build_mapping(lang: Literal["tr", "en"], dims: int) -> dict[str, Any]:
    """Settings and mappings body for one passage index."""
    text_analyzer, folded_analyzer = (
        ("tr_policy", "tr_folded") if lang == "tr" else ("english",) * 2
    )
    keyword: dict[str, Any] = {"type": "keyword"}
    # Metadata only: carried for display, never searched in M0.
    meta_text: dict[str, Any] = {"type": "text", "index": False}
    properties: dict[str, Any] = {
        **{
            f: keyword
            for f in (
                "collection_id",
                "passage_id",
                "clause_ids",
                "doc_id",
                "family",
                "version",
                "translation_status",
                "source_path",
                "source_commit",
                "license",
            )
        },
        **{f: meta_text for f in ("doc_title", "heading", "validity_basis", "basis_question")},
        "text": {
            "type": "text",
            "analyzer": text_analyzer,
            "fields": {"folded": {"type": "text", "analyzer": folded_analyzer}},
        },
        "body": {"type": "text", "index": False},
        "embedding": {"type": "dense_vector", "dims": dims, "index": True, "similarity": "cosine"},
        "valid_from": {"type": "date"},
        "valid_to": {"type": "date"},
        "start": {"type": "integer"},
        "end": {"type": "integer"},
    }
    return {"settings": _settings(lang), "mappings": {"properties": properties}}
