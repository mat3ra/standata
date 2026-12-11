from typing import Dict, List

from mat3ra.utils.search import rank_materials_by_query


def rank_filenames(query: str, search_item_by_filename: Dict[str, dict]) -> List[str]:
    """
    Returns the filenames whose search items (dicts with "name" and "formula") match ``query``, best match first
    (see ``rank_materials_by_query``).
    """
    items = [{**item, "filename": filename} for filename, item in search_item_by_filename.items()]
    return [item["filename"] for item in rank_materials_by_query(query, items)]
