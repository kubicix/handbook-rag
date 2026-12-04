from datetime import date
from typing import Any


def build_filters(
    collection_id: str, as_of: date | None, restrict_clause_ids: list[str] | None
) -> list[dict[str, Any]]:
    """Filter clauses shared by every search method. Always includes the collection."""
    filters: list[dict[str, Any]] = [{"term": {"collection_id": collection_id}}]
    if as_of is not None:
        day = as_of.isoformat()
        filters.append(
            {
                "bool": {
                    "should": [
                        {"bool": {"must_not": {"exists": {"field": "version"}}}},
                        {
                            "bool": {
                                "filter": [
                                    _open_ended("valid_from", "lte", day),
                                    _open_ended("valid_to", "gte", day),
                                ]
                            }
                        },
                    ],
                    "minimum_should_match": 1,
                }
            }
        )
    if restrict_clause_ids is not None:
        filters.append({"terms": {"clause_ids": restrict_clause_ids}})
    return filters


def _open_ended(field: str, op: str, day: str) -> dict[str, Any]:
    return {
        "bool": {
            "should": [
                {"range": {field: {op: day}}},
                {"bool": {"must_not": {"exists": {"field": field}}}},
            ],
            "minimum_should_match": 1,
        }
    }
