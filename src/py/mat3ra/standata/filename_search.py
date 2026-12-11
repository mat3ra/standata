from typing import List
from urllib.parse import unquote

from mat3ra.utils.search import rank_materials_by_query


def rank_filenames(query: str, filenames: List[str]) -> List[str]:
    """
    Returns the filenames matching ``query``, best match first (see ``rank_materials_by_query``).

    Standata names material files formula first ("SiO2-[Quartz]-HEX_[P3_121]_3D_[Bulk]-[mp-7000].json"): the part
    before "-[" is the formula and the rest is the name. Other filenames are the name as a whole. Encoded characters
    are decoded first, so "P2_1/c" finds "P2_1%2Fc".
    """
    materials = [
        {"name": unquote(filename.split("-[", 1)[-1]), "formula": filename.split("-[", 1)[0], "filename": filename}
        for filename in filenames
    ]
    return [material["filename"] for material in rank_materials_by_query(query, materials)]
