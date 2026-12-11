import pytest

from mat3ra.standata.filename_search import rank_filenames
from mat3ra.standata.materials import Materials

WORKFLOW_BAND_GAP = "espresso/band_gap.json"
WORKFLOW_BAND_GAP_HSE = "espresso/band_gap_dos_hse.json"
WORKFLOW_FORMATION_ENERGY = "espresso/formation_energy.json"
WORKFLOW_DEFECT_FORMATION_ENERGY = "espresso/defect_formation_energy.json"
MATERIAL_OXYGEN = "O2-[Oxygen]-MCLC_[C2%2Fm]_3D_[Bulk]-[mp-12957].json"
MATERIAL_SILICA = "SiO2-[Quartz]-HEX_[P3_121]_3D_[Bulk]-[mp-7000].json"
MATERIAL_GERMANIUM = "Ge-[Germanium]-FCC_[Fd-3m]_3D_[Bulk]-[mp-32].json"
MATERIAL_SILICON_GERMANIUM = "SiGe-[Silicon-Germanium]-FCC_[F-43m]_3D_[Bulk]-[mp-1219182].json"
MATERIAL_SILICON = "Si-[Silicon]-FCC_[Fd-3m]_3D_[Bulk]-[mp-149].json"
MATERIAL_TIN = "Sn-[Tin]-FCC_[Fd-3m]_3D_[Bulk]-[mp-117].json"
MATERIAL_TIN_OXIDE = "SnO-[Tin_Oxide]-TET_[P4%2Fnmm]_3D_[Bulk]-[mp-2097].json"
MATERIAL_TIN_DIOXIDE = "SnO2-[Tin_Dioxide]-TET_[P4_2%2Fmnm]_3D_[Bulk]-[mp-856].json"
MATERIAL_MOLYBDENUM_DISULFIDE = "MoS2-[Molybdenum_Disulfide]-HEX_[P-6m2]_2D_[Monolayer]-[2dm-3150].json"
MATERIAL_PLATINUM = "Pt-[Platinum]-FCC_[Fm-3m]_3D_[Bulk]-[mp-126].json"
MATERIAL_TITANIUM_NITRIDE = "TiN-[Titanium_Nitride]-FCC_[Fm-3m]_3D_[Bulk]-[mp-492].json"
MATERIAL_HAFNIUM = "Hf-[Hafnium]-HEX_[P6_3%2Fmmc]_3D_[Bulk]-[mp-103].json"
MATERIAL_HAFNIUM_DIOXIDE_ORTHORHOMBIC = "HfO2-[Hafnium_IV_Oxide]-ORC_[Pnma]_3D_[Bulk]-[mp-741].json"
MATERIAL_HAFNIUM_DIOXIDE_MONOCLINIC = "HfO2-[Hafnium_IV_Oxide]-MCL_[P2_1%2Fc]_3D_[Bulk]-[mp-352].json"
MATERIAL_INTERFACE = "HfSi2O2-[HfO2(001)-Si(001)_Interface]-TRI_[P1]_2D_[Interface]-[m3-3xvWqhJ8cJbzwgbDc].json"

QUERY_BAND_GAP = "band_gap"
QUERY_OXYGEN = "O2"
QUERY_BAD_GAP = "bad_gap"
QUERY_TITANIUM_NITRIDE = "TiN"
QUERY_TIN = "Tin"

FORMATION_ENERGY_CANDIDATES = [WORKFLOW_DEFECT_FORMATION_ENERGY, WORKFLOW_FORMATION_ENERGY]
HAFNIUM_CANDIDATES = [MATERIAL_HAFNIUM, MATERIAL_HAFNIUM_DIOXIDE_ORTHORHOMBIC, MATERIAL_HAFNIUM_DIOXIDE_MONOCLINIC]
PSEUDOPOTENTIALS_PBE = ["gbrv_us_pbesol.json", "vasp_paw_pbe_5.4.json", "gbrv_us_pbe.json"]


@pytest.mark.parametrize(
    ("query", "filenames", "expected_order"),
    [
        (QUERY_BAND_GAP, [WORKFLOW_BAND_GAP_HSE, WORKFLOW_BAND_GAP], [WORKFLOW_BAND_GAP, WORKFLOW_BAND_GAP_HSE]),
        ("Band Gap", [WORKFLOW_BAND_GAP_HSE, WORKFLOW_BAND_GAP], [WORKFLOW_BAND_GAP, WORKFLOW_BAND_GAP_HSE]),
        (
            "formation_energy",
            FORMATION_ENERGY_CANDIDATES,
            [WORKFLOW_FORMATION_ENERGY, WORKFLOW_DEFECT_FORMATION_ENERGY],
        ),
        ("silicon", [MATERIAL_SILICON_GERMANIUM, MATERIAL_SILICON], [MATERIAL_SILICON, MATERIAL_SILICON_GERMANIUM]),
        ("Silicon", [MATERIAL_SILICON_GERMANIUM, MATERIAL_SILICON], [MATERIAL_SILICON, MATERIAL_SILICON_GERMANIUM]),
        ("pbe", PSEUDOPOTENTIALS_PBE, ["gbrv_us_pbe.json", "vasp_paw_pbe_5.4.json", "gbrv_us_pbesol.json"]),
        ("PBE", PSEUDOPOTENTIALS_PBE, ["gbrv_us_pbe.json", "vasp_paw_pbe_5.4.json", "gbrv_us_pbesol.json"]),
    ],
)
def test_rank_filenames_ranks_the_intended_match_first(query, filenames, expected_order):
    assert rank_filenames(query, filenames) == expected_order


@pytest.mark.parametrize(
    ("query", "filenames", "expected"),
    [
        (QUERY_OXYGEN, [MATERIAL_SILICA, MATERIAL_OXYGEN], [MATERIAL_OXYGEN, MATERIAL_SILICA]),
        ("Ge", [MATERIAL_SILICON_GERMANIUM, MATERIAL_GERMANIUM], [MATERIAL_GERMANIUM, MATERIAL_SILICON_GERMANIUM]),
        (
            "Si",
            [MATERIAL_SILICA, MATERIAL_SILICON_GERMANIUM, MATERIAL_INTERFACE, MATERIAL_SILICON],
            [MATERIAL_SILICON, MATERIAL_INTERFACE, MATERIAL_SILICA, MATERIAL_SILICON_GERMANIUM],
        ),
        (
            "HfO2",
            [MATERIAL_INTERFACE, MATERIAL_HAFNIUM, MATERIAL_HAFNIUM_DIOXIDE_ORTHORHOMBIC],
            [MATERIAL_HAFNIUM_DIOXIDE_ORTHORHOMBIC, MATERIAL_INTERFACE],
        ),
        ("Hafn", [MATERIAL_HAFNIUM], [MATERIAL_HAFNIUM]),
        ("titan", [MATERIAL_PLATINUM, MATERIAL_TITANIUM_NITRIDE], [MATERIAL_TITANIUM_NITRIDE]),
        ("ti", [MATERIAL_PLATINUM], []),
        ("Sn", [MATERIAL_MOLYBDENUM_DISULFIDE], []),
        ("fcc", [MATERIAL_SILICA, MATERIAL_SILICON], [MATERIAL_SILICON]),
    ],
)
def test_rank_filenames_matches_formulas_and_word_beginnings(query, filenames, expected):
    assert rank_filenames(query, filenames) == expected


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        (QUERY_TITANIUM_NITRIDE, [MATERIAL_TITANIUM_NITRIDE]),
        (QUERY_TIN, [MATERIAL_TIN, MATERIAL_TIN_OXIDE, MATERIAL_TIN_DIOXIDE]),
        ("tin", [MATERIAL_TIN, MATERIAL_TIN_OXIDE, MATERIAL_TIN_DIOXIDE, MATERIAL_TITANIUM_NITRIDE]),
        ("Sn", [MATERIAL_TIN, MATERIAL_TIN_OXIDE, MATERIAL_TIN_DIOXIDE]),
    ],
)
def test_rank_filenames_respects_letter_case_of_formulas(query, expected):
    candidates = [MATERIAL_TITANIUM_NITRIDE, MATERIAL_TIN_DIOXIDE, MATERIAL_TIN_OXIDE, MATERIAL_TIN]
    assert rank_filenames(query, candidates) == expected


@pytest.mark.parametrize("query", ["HfO2 MCL", "MCL, HfO2", "HfO2.*MCL", "Hafnium.*MCL", "Hafnium IV Oxide, MCL"])
def test_rank_filenames_matches_all_words_in_any_order(query):
    assert rank_filenames(query, HAFNIUM_CANDIDATES) == [MATERIAL_HAFNIUM_DIOXIDE_MONOCLINIC]


def test_rank_filenames_decodes_encoded_characters():
    # "/" is stored as "%2F" in filenames, so space groups are searchable as written: "P2_1/c"
    assert rank_filenames("P2_1/c", HAFNIUM_CANDIDATES) == [MATERIAL_HAFNIUM_DIOXIDE_MONOCLINIC]


@pytest.mark.parametrize(
    ("query_with_extension", "query_bare"),
    [
        ("formation_energy.json", "formation_energy"),
        ("defect_formation_energy.json", "defect_formation_energy"),
        ("band_gap.json", "band_gap"),
    ],
)
def test_rank_filenames_ignores_trailing_extension(query_with_extension, query_bare):
    candidates = FORMATION_ENERGY_CANDIDATES + [WORKFLOW_BAND_GAP, WORKFLOW_BAND_GAP_HSE]
    assert rank_filenames(query_with_extension, candidates) == rank_filenames(query_bare, candidates)
    assert rank_filenames(query_with_extension, candidates), "extension-suffixed query must still match"


def test_rank_filenames_rejects_typo_queries():
    assert rank_filenames(QUERY_BAD_GAP, [WORKFLOW_BAND_GAP_HSE, WORKFLOW_BAND_GAP]) == []


@pytest.mark.parametrize(
    ("query", "expected_name_prefix"),
    [
        (QUERY_OXYGEN, "O2, Oxygen"),
        (QUERY_TITANIUM_NITRIDE, "TiN, Titanium Nitride"),
        (QUERY_TIN, "Sn, Tin"),
        ("Hafnium.*MCL", "HfO2, Hafnium IV Oxide, MCL"),
        ("Silicon.*100.*reconstructed", "Si, Silicon (100) surface (reconstructed)"),
        ("MoS2 2D", "MoS2, Molybdenum Disulfide, HEX (P-6m2) 2D"),
    ],
)
def test_materials_get_by_name_first_match(query, expected_name_prefix):
    material = Materials.get_by_name_first_match(query)
    assert material["name"].startswith(expected_name_prefix)
