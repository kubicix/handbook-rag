"""Decide whether a question is Turkish or English.

The answer path depends on the result: a Turkish question runs the M3 path (prompt p4), an
English question runs the English path. A wrong "en" on a Turkish question would silently
change the measured Turkish path, so the default is "tr".

The rule:

1. Replace "İ" with "i" and call ``str.lower()``. This is not ``tr_fold``: mapping "I" to "ı"
   would turn the English word "I" into a Turkish letter. The typographic apostrophe is read
   as a plain one. Words are runs of letters and apostrophes; digits and punctuation split.
2. ``en`` counts the words in ``EN_WORDS``. ``tr`` counts the words in ``TR_WORDS`` and the
   words that contain one of ``çğışöü``.
3. The result is "en" when ``en >= 2`` and ``en > tr``, or when ``en == 1``, ``tr == 0`` and
   the question has at most four words. Otherwise it is "tr".

``EN_WORDS`` holds no word that is also Turkish once its diacritics are dropped (``on``,
``is``, ``can``, ``bin``, ``son``, ``pay``, ``limit``, ``plan``, ``program``). ``on`` and
``is`` are in ``TR_WORDS`` instead, so ASCII-typed Turkish ("on gun izin", "is yerinde") stays
Turkish.

Both lists were fitted on the dev questions only (``dev.jsonl`` and ``dev-en.jsonl``), never
on the test questions.
"""

import re
from typing import Literal

QuestionLang = Literal["tr", "en"]

EN_WORDS = frozenset(
    {
        "the", "a", "an", "what", "how", "when", "where", "which", "who", "why",
        "do", "does", "did", "am", "are", "was", "were", "my", "me", "you", "your",
        "i", "i'm", "i've", "have", "has", "get", "many", "much", "for", "of", "to",
        "with", "about", "should", "will", "would", "could", "there", "this", "that",
        "it", "if", "after", "before", "from", "be", "policy", "leave", "days",
        "salary", "allowance",
    }
)  # fmt: skip

TR_WORDS = frozenset(
    {
        "ne", "nedir", "nasil", "kac", "mi", "mu", "mudur", "var", "yok", "icin", "ben",
        "benim", "bu", "su", "ve", "ile", "gun", "izin", "izni", "maas", "nereden",
        "nerede", "zaman", "hangi", "neden", "kadar", "olur", "sonra", "once", "yillik",
        "bir", "de", "da", "ki", "gibi", "on", "is",
    }
)  # fmt: skip

_TURKISH_LETTERS = frozenset("çğışöü")
_WORDS = re.compile(r"(?:[^\W\d_]|')+")


def _words(question: str) -> list[str]:
    text = question.replace("İ", "i").lower().replace("’", "'")
    return [w for w in (m.strip("'") for m in _WORDS.findall(text)) if w]


def detect_question_language(question: str) -> QuestionLang:
    words = _words(question)
    en = sum(w in EN_WORDS for w in words)
    tr = sum(w in TR_WORDS or any(c in _TURKISH_LETTERS for c in w) for w in words)
    if (en >= 2 and en > tr) or (en == 1 and tr == 0 and len(words) <= 4):
        return "en"
    return "tr"
