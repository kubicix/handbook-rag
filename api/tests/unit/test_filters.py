from datetime import date

from handbook_rag.retrieval.filters import build_filters


def test_filters():
    assert build_filters("clef", None, None) == [{"term": {"collection_id": "clef"}}]
    f = build_filters("ornek-sirket", date(2025, 12, 31), ["egitim/2025/limit"])
    assert {"terms": {"clause_ids": ["egitim/2025/limit"]}} in f
    assert {
        "bool": {
            "should": [
                {"bool": {"must_not": {"exists": {"field": "version"}}}},
                {
                    "bool": {
                        "filter": [
                            {
                                "bool": {
                                    "should": [
                                        {"range": {"valid_from": {"lte": "2025-12-31"}}},
                                        {"bool": {"must_not": {"exists": {"field": "valid_from"}}}},
                                    ],
                                    "minimum_should_match": 1,
                                }
                            },
                            {
                                "bool": {
                                    "should": [
                                        {"range": {"valid_to": {"gte": "2025-12-31"}}},
                                        {"bool": {"must_not": {"exists": {"field": "valid_to"}}}},
                                    ],
                                    "minimum_should_match": 1,
                                }
                            },
                        ]
                    }
                },
            ],
            "minimum_should_match": 1,
        }
    } in f
