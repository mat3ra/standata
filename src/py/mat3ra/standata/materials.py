from typing import Dict
from urllib.parse import unquote

from .base import Standata, StandataData
from .data.materials import materials_data


class Materials(Standata):
    data_dict: Dict = materials_data
    data: StandataData = StandataData(data_dict)

    @classmethod
    def get_search_item(cls, filename: str) -> dict:
        """
        Returns the formula and name of a material filename, formula first ("SiO2-[Quartz]-HEX_[P3_121]_3D_[Bulk]-…"),
        decoded so that "P2_1/c" finds "P2_1%2Fc".
        """
        formula, _, name = filename.partition("-[")
        return {"name": unquote(name), "formula": formula}
