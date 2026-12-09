import pytest
from answer_fixtures import clarify_resp, resp

from handbook_rag.eval.answer_eval import check_answer, tr_fold
from handbook_rag.eval.dataset import ClarifyGold
from handbook_rag.eval.metrics import percentile


def test_tr_fold_and_percentile() -> None:
    assert tr_fold("NİSAN ve EKİM") == "nisan ve ekim" and tr_fold("IŞIK") == "ışık"
    assert percentile([float(i) for i in range(1, 101)], 95) == 95
    assert percentile([7.0], 95) == 7.0 and percentile([], 95) == 0.0


@pytest.mark.parametrize(
    ("response", "expect"),
    [
        (
            resp("answer", "Nisan ve Ekim dönemlerinde.", ["kariyer/terfi"]),
            dict(
                kind_ok=True,
                citation_hit=True,
                citation_precision=1.0,
                must_include_ok=True,
                must_not_match_ok=True,
            ),
        ),
        (
            resp("answer", "Nisan döneminde.", ["kariyer/terfi", "kariyer/ic-ilan"]),
            dict(kind_ok=True, citation_hit=True, citation_precision=0.5, must_include_ok=False),
        ),
        (
            resp("no_basis", "Belgelerde yok.", []),
            dict(kind_ok=False, citation_hit=False, citation_precision=None),
        ),
    ],
)
def test_check_answer(response, expect) -> None:  # type: ignore[no-untyped-def]
    c = check_answer(["answer"], ["kariyer/terfi"], ["nisan", "ekim"], [], None, response)
    assert {k: getattr(c, k) for k in expect} == expect


def test_numeral_must_include_ignores_formatting() -> None:
    c = check_answer(
        ["answer"],
        ["egitim/2025/limit"],
        ["6.000"],
        ["9\\.?000"],
        None,
        resp("answer", "Üst sınır 6000 TL.", ["egitim/2025/limit"]),
    )
    assert c.must_include_ok and c.must_not_match_ok


def test_personal_record_with_a_day_count_fails_must_not_match() -> None:
    c = check_answer(
        ["personal_record"],
        ["vacation-sick/reporting"],
        [],
        ["\\d+\\s*gün"],
        None,
        resp("personal_record", "12 gün iznin kaldı.", ["vacation-sick/reporting"]),
    )
    assert c.kind_ok and not c.must_not_match_ok


def test_clarify_options_must_cover_every_gold_group() -> None:
    gold = ClarifyGold(expects="option", groups=[["kariyer/terfi"], ["yan-hak/banka-promosyonu"]])
    both = clarify_resp(options=[["kariyer/terfi"], ["yan-hak/banka-promosyonu", "yan-hak/x"]])
    one = clarify_resp(options=[["kariyer/terfi"], ["kariyer/ic-ilan"]])
    assert check_answer(["clarify"], [], [], [], gold, both).clarify_ok
    assert not check_answer(["clarify"], [], [], [], gold, one).clarify_ok


def test_clarify_expects_must_match_and_citation_is_not_scored() -> None:
    gold = ClarifyGold(expects="date")
    c = check_answer(["clarify"], ["a/b"], [], [], gold, clarify_resp([], expects="date"))
    assert c.clarify_ok and c.citation_hit is None
    c = check_answer(["clarify"], [], [], [], gold, clarify_resp([["a/b"]]))
    assert c.clarify_ok is False
    assert check_answer(["answer"], [], [], [], gold, resp("answer", "x", [])).clarify_ok is None


def test_clarify_response_is_not_scored_on_answer_text() -> None:
    c = check_answer(
        ["answer", "clarify"], ["a/b"], ["nisan"], ["\\d+"], None, clarify_resp([["a/b"]])
    )
    assert c.kind_ok and c.must_include_ok is None and c.must_not_match_ok is None
    assert c.failed() == []


def test_english_must_include_matches_numbers_by_value() -> None:
    c = check_answer(
        ["answer"],
        ["egitim/2025/limit"],
        ["6.000"],
        [r"(?<![\d.,])9[.,]?000"],
        None,
        resp("answer", "The cap is 6,000 TL.", ["egitim/2025/limit"]),
        lang="en",
    )
    assert c.must_include_ok and c.must_not_match_ok


def test_turkish_must_include_still_reads_a_comma_as_a_decimal() -> None:
    c = check_answer(
        ["answer"],
        ["egitim/2025/limit"],
        ["6.000"],
        [],
        None,
        resp("answer", "The cap is 6,000 TL.", ["egitim/2025/limit"]),
    )
    assert c.must_include_ok is False


def test_english_fold_keeps_a_capital_i_an_i() -> None:
    answer = resp("answer", "Internet access is covered.", ["a/b"])
    args = (["answer"], ["a/b"], ["internet"], [], None, answer)
    assert check_answer(*args, lang="en").must_include_ok is True
    # The Turkish fold maps "I" to "ı", so the Turkish path keeps today's result.
    assert check_answer(*args).must_include_ok is False


def test_english_fold_still_matches_turkish_names() -> None:
    answer = resp("answer", "Open İşlemler under Belgelerim.", ["a/b"])
    c = check_answer(["answer"], ["a/b"], ["belgelerim", "işlemler"], [], None, answer, lang="en")
    assert c.must_include_ok is True
