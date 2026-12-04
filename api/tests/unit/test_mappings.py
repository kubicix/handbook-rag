from handbook_rag.index.mappings import build_mapping, index_name


def test_index_name() -> None:
    assert index_name("tr", "clause", "bge-m3-567m") == "hb-tr-clause-bge-m3-567m"


def test_embedding_dims() -> None:
    props = build_mapping("tr", 64)["mappings"]["properties"]
    assert props["embedding"]["dims"] == 64
    assert props["embedding"]["similarity"] == "cosine"


def test_english_uses_english_analyzer() -> None:
    props = build_mapping("en", 8)["mappings"]["properties"]
    assert props["text"]["analyzer"] == "english"
    assert props["text"]["fields"]["folded"]["analyzer"] == "english"
