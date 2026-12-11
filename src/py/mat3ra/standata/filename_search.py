from typing import Dict, List
from urllib.parse import unquote

from mat3ra.utils.search import rank_materials_by_query


def rank_filenames(query: str, filenames: List[str], name_by_filename: Dict[str, str]) -> List[str]:
    """
    Returns the filenames matching ``query``, best match first (see ``rank_materials_by_query``).

    Standata names material files formula first ("SiO2-[Quartz]-HEX_[P3_121]_3D_[Bulk]-[mp-7000].json"): the part
    before "-[" is the formula and the rest is the name. Other filenames are searched with their entity's name in front
    ("Valence Band Offset (Block Average)" finds "espresso/valence_band_offset_bulk.json"). Encoded characters are
    decoded first, so "P2_1/c" finds "P2_1%2Fc".
    """
    materials = []
    for filename in filenames:
        formula, material_separator, material_name = filename.partition("-[")
        name = unquote(material_name) if material_separator else f"{name_by_filename.get(filename, '')} {filename}"
        materials.append({"name": name, "formula": formula, "filename": filename})
    return [material["filename"] for material in rank_materials_by_query(query, materials)]
