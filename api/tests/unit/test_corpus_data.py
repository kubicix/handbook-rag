import re
from datetime import date
from pathlib import Path

from handbook_rag.corpus.loader import load_collection
from handbook_rag.corpus.model import Clause
from handbook_rag.corpus.validate import validate_collection

DATA = Path(__file__).parents[3] / "data" / "collections"

EXPECTED_OS = {
    "bordro/erisim",
    "bordro/itiraz",
    "bordro/odeme-gunu",
    "kariyer/terfi",
    "kariyer/performans-gorusmesi",
    "kariyer/ic-ilan",
    "yan-hak/banka-promosyonu",
    "yan-hak/banka-degisikligi",
    "egitim/2025/limit",
    "egitim/2026/limit",
    "egitim/basvuru",
    "egitim/uygun-harcamalar",
    "egitim-izni/sinav-izni",
    "egitim-izni/konferans",
    "izin/yillik-hak",
    "izin/bildirim",
    "izin/devir",
    "izin/bakiye",
    "hastalik/rapor-bildirimi",
    "hastalik/ucret",
    "masraf/beyan-suresi",
    "masraf/onay-limitleri",
    "masraf/belgeler",
    "yemek/2025/gunluk-tutar",
    "yemek/2026/gunluk-tutar",
    "yemek/kullanim",
    "uzaktan/gun-sayisi",
    "uzaktan/ekipman",
    "uzaktan/yurtdisi",
    "referans/tutar",
    "referans/odeme-kosulu",
    "ise-baslangic/deneme-suresi",
    "ise-baslangic/evraklar",
    "fazla-mesai/onay",
    "fazla-mesai/karsilik",
    "ekipman/zimmet",
    "ekipman/ariza",
    "ekipman/iade",
}


def by_id(clauses: list[Clause]) -> dict[str, Clause]:
    return {c.clause_id: c for c in clauses}


def test_real_collections_validate() -> None:
    for cid in ("clef", "ornek-sirket"):
        assert validate_collection(DATA, cid) == []


def test_pilot_clauses_exist_in_turkish() -> None:
    clef = by_id(load_collection(DATA, "clef", "tr"))
    assert {
        "vacation-sick/vacation",
        "vacation-sick/sick-leave",
        "vacation-sick/reporting",
        "vacation-sick/chronic-illness",
    } <= set(clef)
    assert "1,25" in clef["vacation-sick/vacation"].text
    assert "15" in clef["vacation-sick/vacation"].text
    os_ = by_id(load_collection(DATA, "ornek-sirket", "tr"))
    assert "Belgelerim" in os_["bordro/erisim"].text
    assert "Bordro inceleme" in os_["bordro/itiraz"].text


def test_reviewed_translations_share_ids_with_originals() -> None:
    tr = {
        c.clause_id
        for c in load_collection(DATA, "clef", "tr")
        if c.translation_status == "reviewed"
    }
    en = {c.clause_id for c in load_collection(DATA, "clef", "en")}
    assert tr <= en


def test_ornek_sirket_has_the_designed_clauses() -> None:
    clauses = load_collection(DATA, "ornek-sirket", "tr")
    assert {c.clause_id for c in clauses} == EXPECTED_OS
    assert len({c.doc_id for c in clauses}) == 14


def test_brief_rules_are_present() -> None:
    c = by_id(load_collection(DATA, "ornek-sirket", "tr"))
    assert "nisan" in c["kariyer/terfi"].text
    assert "ekim" in c["kariyer/terfi"].text
    assert "6.000 TL" in c["egitim/2025/limit"].text
    assert c["egitim/2025/limit"].valid_to == date(2025, 12, 31)
    assert "9.000 TL" in c["egitim/2026/limit"].text
    assert c["egitim/2026/limit"].valid_from == date(2026, 1, 1)
    assert not re.search(r"\d", c["yan-hak/banka-promosyonu"].text)
    assert {
        c["yemek/2025/gunluk-tutar"].family,
        c["yemek/2026/gunluk-tutar"].family,
    } == {"yemek/gunluk-tutar"}


def test_clef_turkish_coverage() -> None:
    tr = load_collection(DATA, "clef", "tr")
    docs = {c.doc_id: c.translation_status for c in tr}
    assert len(docs) == 36
    assert sum(1 for s in docs.values() if s == "machine") >= 30
