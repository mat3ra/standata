from typing import List
from urllib.parse import unquote

from mat3ra.utils.search import rank_materials_by_query


def rank_filenames(query: str, filenames: List[str]) -> List[str]:
    """
    Returns the filenames matching ``query``, best match first (see ``rank_materials_by_query``).

    A filename is searched as a material named by the filename, with its first token as the formula: standata
    names material files formula first ("SiO2-[Quartz]-HEX_[P3_121]_3D_[Bulk]-[mp-7000].json"). Encoded characters
    are decoded first, so "P2_1/c" finds "P2_1%2Fc".
    """
    materials = [
        {"name": unquote(filename), "formula": filename.split("-")[0], "filename": filename} for filename in filenames
    ]
    return [material["filename"] for material in rank_materials_by_query(query, materials)]
