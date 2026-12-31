import re
from pathlib import Path
from typing import List, Optional, Tuple
from urllib.parse import unquote

WORD_PATTERN = re.compile(r"[^\W_]+")


def _split_into_words(text: str) -> List[str]:
    """
    Returns the words of ``text``: runs of letters and digits, split at anything else
    ("TiN-[Titanium_Nitride]" -> ["TiN", "Titanium", "Nitride"]).
    """
    return WORD_PATTERN.findall(text)


def _has_capital_letter(word: str) -> bool:
    return any(character.isupper() for character in word)


def _words_match(query_word: str, name_word: str) -> bool:
    """
    Returns whether a query word equals a word of a name.

    Letter case counts only when both words contain capitals ("smart case"): chemical formulas are
    case-sensitive, so "TiN" never matches "Tin" (Sn) and "Co" never matches "CO", while "silicon"
    still matches "Silicon" and "Band Gap" matches "band_gap".
    """
    if _has_capital_letter(query_word) and _has_capital_letter(name_word):
        return query_word == name_word
    return query_word.casefold() == name_word.casefold()


def _match_sort_key(query_words: List[str], filename: str) -> Optional[Tuple[int, int, str]]:
    """
    Returns a sort key ranking ``filename`` against the query words, or ``None`` unless every query
    word equals a word of the filename, its directory and extension included.

    Names with fewer words beyond the query rank first, so an exact name wins ("band_gap" before
    "band_gap_dos_hse"). Then shorter names, then filenames alphabetically, giving a deterministic order.
    """
    filename_words = _split_into_words(unquote(filename))
    if not all(any(_words_match(query_word, word) for word in filename_words) for query_word in query_words):
        return None
    name = unquote(Path(filename).stem)
    unmatched_word_count = sum(
        not any(_words_match(query_word, word) for query_word in query_words) for word in _split_into_words(name)
    )
    return unmatched_word_count, len(name), filename


def rank_filenames(query: str, filenames: List[str]) -> List[str]:
    """
    Returns the filenames matching ``query``, best match first.

    A filename matches when every word of the query equals one of its words, in any order. Words are
    whole, never substrings ("O2" does not find "SiO2", "Ge" does not find "SiGe"), and punctuation only
    separates them, so "HfO2 MCL", "MCL, HfO2" and "HfO2.*MCL" are the same query. Letter case counts when
    both words have capitals (see ``_words_match``). Encoded characters in filenames are decoded first,
    so "P2_1/c" finds "P2_1%2Fc".

    A file extension is a word like any other: "band_gap.json" and "band_gap" find the same files in the
    same order. An empty or punctuation-only query matches nothing.
    """
    query_words = _split_into_words(query)
    if not query_words:
        return []
    matches = (_match_sort_key(query_words, filename) for filename in filenames)
    return [filename for *_, filename in sorted(match for match in matches if match is not None)]
