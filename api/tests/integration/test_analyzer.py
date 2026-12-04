import pytest
from elasticsearch import AsyncElasticsearch


async def tokens(es: AsyncElasticsearch, index: str, field: str, text: str) -> list[str]:
    resp = await es.indices.analyze(index=index, field=field, text=text)
    return [t["token"] for t in resp["tokens"]]


@pytest.mark.integration
async def test_tr_policy_analyzer(es: AsyncElasticsearch, tr_index: str) -> None:
    async def t(s: str) -> list[str]:
        return await tokens(es, tr_index, "text", s)

    async def f(s: str) -> list[str]:
        return await tokens(es, tr_index, "text.folded", s)

    assert "2025" in await t("2025’te") and "2025" in await t("2025'te")
    assert await t("Şirket’in") == await t("şirket")
    assert await t("İzinler") == await t("izinler") and len(await t("İzinler")) == 1
    assert await t("6.000 TL") == await t("6000 TL")
    assert await t("ılık") != await t("ilik")  # dotless i stays distinct in `text`
    assert await f("maaş") == await f("maas")
    assert await f("İZİN") == await f("izin")


@pytest.mark.integration
async def test_stemmer_unifies_possessive_case(es: AsyncElasticsearch, tr_index: str) -> None:
    assert await tokens(es, tr_index, "text", "bordromu") == await tokens(
        es, tr_index, "text", "bordro"
    )


@pytest.mark.integration
@pytest.mark.xfail(
    strict=True,
    reason=(
        "The built-in Turkish stemmer leaves the forms apart: 'izinlerim' -> ['izin'] but "
        "'izin' -> ['iz'] (it reads the bare noun as iz + possessive -in). See ADR 0002 notes."
    ),
)
async def test_stemmer_unifies_plural_possessive(es: AsyncElasticsearch, tr_index: str) -> None:
    assert await tokens(es, tr_index, "text", "izinlerim") == await tokens(
        es, tr_index, "text", "izin"
    )
