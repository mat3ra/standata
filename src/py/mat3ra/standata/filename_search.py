import re
from pathlib import Path
from typing import List, Optional, Tuple
from urllib.parse import unquote

from mat3ra.periodic_table import PERIODIC_TABLE

WORD_PATTERN = re.compile(r"[^\W_]+")
FORMULA_PATTERN = re.compile(rf"(?:(?:{'|'.join(PERIODIC_TABLE)})\d*)+")


def _split_into_words(text: str) -> List[str]:
    """
    Returns the words of ``text``: runs of letters and digits, split at anything else
    ("TiN-[Titanium_Nitride]" -> ["TiN", "Titanium", "Nitride"]).
    """
    return WORD_PATTERN.findall(text)


def _is_formula(word: str) -> bool:
    return FORMULA_PATTERN.fullmatch(word) is not None


def _words_match(query_word: str, name_word: str, whole: bool = False) -> bool:
    """
    Returns whether a query word matches a word of a name.

    A formula (element symbols with counts: "TiN", "Sn", "SiO2") matches only the same formula, letter
    case included, so "tin" never matches "TiN". Other words match other words regardless of case, as a
    whole word or, unless ``whole``, as its beginning ("titan" matches "Titanium", "ti" never "Platinum").
    """
    if _is_formula(query_word) or _is_formula(name_word):
        return query_word == name_word
    if whole:
        return query_word.casefold() == name_word.casefold()
    return name_word.casefold().startswith(query_word.casefold())


def _match_sort_key(query_words: List[str], filename: str) -> Optional[Tuple[bool, int, int, str]]:
    """
    Returns a sort key ranking ``filename`` against the query words, or ``None`` unless every query
    word matches a word of the filename, its directory and extension included.

    Names matching every query word as a whole word rank before names matched by a word's beginning.
    Then names with fewer words beyond the query, so an exact name wins ("band_gap" before
    "band_gap_dos_hse"). Then shorter names, then filenames alphabetically, giving a deterministic order.
    """
    filename_words = _split_into_words(unquote(filename))
    if not all(any(_words_match(query_word, word) for word in filename_words) for query_word in query_words):
        return None
    has_prefix_match = not all(
        any(_words_match(query_word, word, whole=True) for word in filename_words) for query_word in query_words
    )
    name = unquote(Path(filename).stem)
    unmatched_word_count = sum(
        not any(_words_match(query_word, word) for query_word in query_words) for word in _split_into_words(name)
    )
    return has_prefix_match, unmatched_word_count, len(name), filename


def rank_filenames(query: str, filenames: List[str]) -> List[str]:
    """
    Returns the filenames matching ``query``, best match first.

    A filename matches when every word of the query matches one of its words, in any order (see
    ``_words_match``). A formula matches only itself ("O2" does not find "SiO2", "Ge" does not find "SiGe"),
    and punctuation only separates words, so "HfO2 MCL", "MCL, HfO2" and "HfO2.*MCL" are the same query.
    Encoded characters in filenames are decoded first, so "P2_1/c" finds "P2_1%2Fc".

    A file extension is a word like any other: "band_gap.json" and "band_gap" find the same files in the
    same order. An empty or punctuation-only query matches nothing.
    """
    query_words = _split_into_words(query)
    if not query_words:
        return []
    matches = (_match_sort_key(query_words, filename) for filename in filenames)
    return [filename for *_, filename in sorted(match for match in matches if match is not None)]
