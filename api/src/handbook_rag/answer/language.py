"""Decide whether a question is Turkish or English.

The answer path depends on the result: a Turkish question runs the M3 path (prompt p4), an
English question runs the English path. A wrong "en" on a Turkish question would silently
change the measured Turkish path, so the default is "tr".

The rule:

1. Normalise to NFC (a decomposed "ü" becomes one letter again), replace "İ" with "i" and
   call ``str.lower()``. This is not ``tr_fold``: mapping "I" to "ı" would turn the English
   word "I" into a Turkish letter. The typographic apostrophe is read as a plain one. Words
   are runs of letters and apostrophes; digits and punctuation split.
2. ``en`` counts the words in ``EN_WORDS``. ``tr`` counts the words in ``TR_WORDS`` and the
   words that contain one of ``çğışöü``.
3. The result is "en" when ``en >= 2`` and ``en > tr``, or when ``en == 1``, ``tr == 0`` and
   the question has at most four words. Otherwise it is the default, "tr".

``EN_WORDS`` holds no word that is also Turkish once its diacritics are dropped (``can``,
``bin``, ``son``, ``pay``, ``limit``, ``plan``, ``program``). ``is`` and ``on`` count for
neither language: they are common English words, and they are also the ASCII spellings of
Turkish "iş" and "on" (ten). Counting them as Turkish sent "What is overtime?" and "What
happens on public holidays?" to Turkish; counting them as English would send short
ASCII-typed Turkish such as "is ilani?" to English.

``EN_WORDS`` also holds common English contractions ("what's", "don't", "i'll") and a few
English HR words ("paid", "holidays", "weekends"), none of which is a Turkish word.
"overtime" is left out on purpose: a Turkish writer may use it inside a Turkish question.

Both lists were fitted on the dev questions (``dev.jsonl`` and ``dev-en.jsonl``) and on
hand-written cases in the unit tests only, never on the test questions.
"""

import re
import unicodedata
from typing import Literal

QuestionLang = Literal["tr", "en"]

EN_WORDS = frozenset(
    {
        "the", "a", "an", "what", "how", "when", "where", "which", "who", "why",
        "do", "does", "did", "am", "are", "was", "were", "my", "me", "you", "your",
        "i", "i'm", "i've", "have", "has", "get", "many", "much", "for", "of", "to",
        "with", "about", "should", "will", "would", "could", "there", "this", "that",
        "it", "if", "after", "before", "from", "be", "policy", "leave", "days",
        "salary", "allowance", "what's", "where's", "how's", "who's", "it's", "i'll",
        "i'd", "don't", "doesn't", "didn't", "can't", "won't", "isn't", "aren't", "there's",
        "that's", "paid", "holidays", "weekends",
    }
)  # fmt: skip

TR_WORDS = frozenset(
    {
        "ne", "nedir", "nasil", "kac", "mi", "mu", "mudur", "var", "yok", "icin", "ben",
        "benim", "bu", "su", "ve", "ile", "gun", "izin", "izni", "maas", "nereden",
        "nerede", "zaman", "hangi", "neden", "kadar", "olur", "sonra", "once", "yillik",
        "bir", "de", "da", "ki", "gibi",
    }
)  # fmt: skip

_TURKISH_LETTERS = frozenset("çğışöü")
_WORDS = re.compile(r"(?:[^\W\d_]|')+")


def _words(question: str) -> list[str]:
    text = unicodedata.normalize("NFC", question).replace("İ", "i").lower().replace("’", "'")
    return [w for w in (m.strip("'") for m in _WORDS.findall(text)) if w]


def detect_question_language(question: str) -> QuestionLang:
    words = _words(question)
    en = sum(w in EN_WORDS for w in words)
    tr = sum(w in TR_WORDS or any(c in _TURKISH_LETTERS for c in w) for w in words)
    if (en >= 2 and en > tr) or (en == 1 and tr == 0 and len(words) <= 4):
        return "en"
    return "tr"
