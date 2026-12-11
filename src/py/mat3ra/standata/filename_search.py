import re
from pathlib import Path
from typing import List, Optional, Tuple
from urllib.parse import unquote

from mat3ra.periodic_table import PERIODIC_TABLE

WORD_PATTERN = re.compile(r"[^\W_]+")
ELEMENT_PATTERN = re.compile("|".join(sorted(PERIODIC_TABLE, key=len, reverse=True)))
FORMULA_PATTERN = re.compile(rf"(?:(?:{ELEMENT_PATTERN.pattern})\d*)+")
WHOLE_WORD, WORD_BEGINNING, FORMULA_CONTAINING_ELEMENTS, FORMULA_WITHOUT_CAPITALS, NO_MATCH = range(5)


def _split_into_words(text: str) -> List[str]:
    """
    Returns the words of ``text``: runs of letters and digits, split at anything else
    ("TiN-[Titanium_Nitride]" -> ["TiN", "Titanium", "Nitride"]).
    """
    return WORD_PATTERN.findall(text)


def _is_formula(word: str) -> bool:
    return FORMULA_PATTERN.fullmatch(word) is not None


def _match_rank(query_word: str, name_word: str) -> int:
    """
    Returns how a query word matches a word of a name, best first.

    A formula (element symbols with counts: "TiN", "Sn", "SiO2") typed with capitals matches the same
    formula, letter case included, then formulas with all of its elements ("Si" matches "SiO2" after "Si").
    Other words match regardless of case: the whole word first, then its beginning ("titan" matches
    "Titanium", "ti" never "Platinum"), then last a formula typed without capitals ("tin" matches "Tin"
    before "TiN", "fcc" matches "FCC").
    """
    if _is_formula(query_word) and _is_formula(name_word):
        if query_word == name_word:
            return WHOLE_WORD
        if set(ELEMENT_PATTERN.findall(query_word)) <= set(ELEMENT_PATTERN.findall(name_word)):
            return FORMULA_CONTAINING_ELEMENTS
        return NO_MATCH
    if _is_formula(query_word) or _is_formula(name_word):
        if query_word.islower() and query_word == name_word.casefold():
            return FORMULA_WITHOUT_CAPITALS
        return NO_MATCH
    if query_word.casefold() == name_word.casefold():
        return WHOLE_WORD
    if name_word.casefold().startswith(query_word.casefold()):
        return WORD_BEGINNING
    return NO_MATCH


def _match_sort_key(query_words: List[str], filename: str) -> Optional[Tuple[int, int, int, str]]:
    """
    Returns a sort key ranking ``filename`` against the query words, or ``None`` unless every query
    word matches a word of the filename, its directory and extension included.

    Names rank by their weakest query word match (see ``_match_rank``). Then names with fewer words beyond
    the query, so an exact name wins ("band_gap" before "band_gap_dos_hse"). Then shorter names, then
    filenames alphabetically, giving a deterministic order.
    """
    filename_words = _split_into_words(unquote(filename))
    weakest_rank = max(min(_match_rank(query_word, word) for word in filename_words) for query_word in query_words)
    if weakest_rank == NO_MATCH:
        return None
    name = unquote(Path(filename).stem)
    unmatched_word_count = sum(
        min(_match_rank(query_word, word) for query_word in query_words) == NO_MATCH for word in _split_into_words(name)
    )
    return weakest_rank, unmatched_word_count, len(name), filename


def rank_filenames(query: str, filenames: List[str]) -> List[str]:
    """
    Returns the filenames matching ``query``, best match first.

    A filename matches when every word of the query matches one of its words, in any order (see
    ``_match_rank``). A formula finds itself before formulas with its elements ("Ge" before "SiGe"), and
    punctuation only separates words, so "HfO2 MCL", "MCL, HfO2" and "HfO2.*MCL" are the same query.
    Encoded characters in filenames are decoded first, so "P2_1/c" finds "P2_1%2Fc".

    A file extension is a word like any other: "band_gap.json" and "band_gap" find the same files in the
    same order. An empty or punctuation-only query matches nothing.
    """
    query_words = _split_into_words(query)
    if not query_words:
        return []
    matches = (_match_sort_key(query_words, filename) for filename in filenames)
    return [filename for *_, filename in sorted(match for match in matches if match is not None)]
