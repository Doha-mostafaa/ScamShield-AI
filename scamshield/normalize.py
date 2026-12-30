"""Text folding that remembers where every character came from.

Rules match against a folded copy (lower case, unified Arabic letters, no hidden
characters). The original is never modified, and every match can be mapped back to it so
that the report quotes exactly what the user received.
"""

from __future__ import annotations

import unicodedata
from dataclasses import dataclass

# Characters that are invisible on screen but split a word for a computer.
WORD_SPLITTERS = set("\u200b\u200c\u200d\u2060\ufeff\u00ad\u180e")
# Text-direction marks. Common in legitimate Arabic text, so they are dropped, not flagged.
DIRECTION_MARKS = set("\u200e\u200f\u061c\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069")
INVISIBLE = WORD_SPLITTERS | DIRECTION_MARKS

_ARABIC_FOLD = str.maketrans("أإآٱىةؤئ", "اااايهوي")
_TATWEEL = "\u0640"


@dataclass(frozen=True)
class Folded:
    text: str
    index: tuple[int, ...]  # index[i] = position in the original of folded character i

    def original_span(self, start: int, end: int) -> tuple[int, int]:
        return self.index[start], self.index[end - 1] + 1


def script_of(ch: str) -> str:
    if not ch.isalpha():
        return ""
    name = unicodedata.name(ch, "")
    for script in ("ARABIC", "LATIN", "CYRILLIC", "GREEK"):
        if script in name:
            return script
    return "OTHER"


def _joins_letters(text: str, i: int) -> bool:
    """True if the invisible character at i sits between two letters of the same script."""
    left = i - 1
    while left >= 0 and text[left] in INVISIBLE:
        left -= 1
    right = i + 1
    while right < len(text) and text[right] in INVISIBLE:
        right += 1
    if left < 0 or right >= len(text):
        return False
    script = script_of(text[left])
    return bool(script) and script == script_of(text[right])


def hidden_splitters(text: str) -> list[int]:
    """Positions of invisible characters placed inside a word.

    The joiners U+200C and U+200D are normal typography between Arabic letters, so there they
    are removed for matching but not reported.
    """
    return [
        i
        for i, ch in enumerate(text)
        if ch in WORD_SPLITTERS
        and _joins_letters(text, i)
        and not (ch in "\u200c\u200d" and script_of(text[i - 1]) in ("ARABIC", ""))
    ]


def fold(text: str) -> Folded:
    """Folded copy used for matching words and phrases."""
    out: list[str] = []
    index: list[int] = []

    def emit(ch: str, i: int) -> None:
        if ch.isspace():
            if ch in "\n\r":
                ch = "\n"
            else:
                ch = " "
            if out and out[-1] in " \n":
                if ch == "\n":
                    out[-1] = "\n"
                return
        # "عاااااجل" -> "عاجل": a letter typed three or more times becomes one
        if script_of(ch) == "ARABIC" and len(out) >= 2 and out[-1] == out[-2] == ch:
            out.pop()
            index.pop()
            return
        out.append(ch)
        index.append(i)

    for i, ch in enumerate(text):
        if ch in DIRECTION_MARKS or ch == _TATWEEL:
            continue
        if ch in WORD_SPLITTERS:
            if not _joins_letters(text, i):
                emit(" ", i)
            continue
        if ch in "’‘`´":
            emit("'", i)
            continue
        for c in unicodedata.normalize("NFKC", ch).lower().translate(_ARABIC_FOLD):
            if unicodedata.category(c) == "Mn":  # Arabic diacritics and other accents
                continue
            digit = unicodedata.digit(c, None)
            emit(str(digit) if digit is not None else c, i)
    return Folded("".join(out), tuple(index))


def strip_hidden(text: str) -> Folded:
    """Copy used for finding URLs: hidden characters removed, letters left alone."""
    out: list[str] = []
    index: list[int] = []
    for i, ch in enumerate(text):
        if ch in INVISIBLE:
            continue
        for c in unicodedata.normalize("NFKC", ch):
            out.append("." if c == "。" else c)
            index.append(i)
    return Folded("".join(out), tuple(index))


def script_counts(text: str) -> dict[str, int]:
    counts: dict[str, int] = {}
    for ch in text:
        script = script_of(ch)
        if script:
            counts[script] = counts.get(script, 0) + 1
    return counts
