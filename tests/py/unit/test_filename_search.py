import pytest

from mat3ra.standata.filename_search import rank_filenames
from mat3ra.standata.materials import Materials
from mat3ra.standata.workflows import WorkflowStandata

WORKFLOW_BAND_GAP = "espresso/band_gap.json"
WORKFLOW_BAND_GAP_HSE = "espresso/band_gap_dos_hse.json"
WORKFLOW_FORMATION_ENERGY = "espresso/formation_energy.json"
WORKFLOW_DEFECT_FORMATION_ENERGY = "espresso/defect_formation_energy.json"
MATERIAL_OXYGEN = "O2-[Oxygen]-MCLC_[C2%2Fm]_3D_[Bulk]-[mp-12957].json"
MATERIAL_SILICA = "SiO2-[Quartz]-HEX_[P3_121]_3D_[Bulk]-[mp-7000].json"
MATERIAL_HAFNIUM = "Hf-[Hafnium]-HEX_[P6_3%2Fmmc]_3D_[Bulk]-[mp-103].json"
MATERIAL_HAFNIUM_DIOXIDE_ORTHORHOMBIC = "HfO2-[Hafnium_IV_Oxide]-ORC_[Pnma]_3D_[Bulk]-[mp-741].json"
MATERIAL_HAFNIUM_DIOXIDE_MONOCLINIC = "HfO2-[Hafnium_IV_Oxide]-MCL_[P2_1%2Fc]_3D_[Bulk]-[mp-352].json"

QUERY_BAND_GAP = "band_gap"
QUERY_OXYGEN = "O2"
QUERY_BAD_GAP = "bad_gap"
QUERY_TITANIUM_NITRIDE = "TiN"
QUERY_TIN = "Tin"

FORMATION_ENERGY_CANDIDATES = [WORKFLOW_DEFECT_FORMATION_ENERGY, WORKFLOW_FORMATION_ENERGY]
HAFNIUM_CANDIDATES = [MATERIAL_HAFNIUM, MATERIAL_HAFNIUM_DIOXIDE_ORTHORHOMBIC, MATERIAL_HAFNIUM_DIOXIDE_MONOCLINIC]


@pytest.mark.parametrize(
    ("query", "filenames", "expected_order"),
    [
        (QUERY_BAND_GAP, [WORKFLOW_BAND_GAP_HSE, WORKFLOW_BAND_GAP], [WORKFLOW_BAND_GAP, WORKFLOW_BAND_GAP_HSE]),
        ("Band Gap", [WORKFLOW_BAND_GAP_HSE, WORKFLOW_BAND_GAP], [WORKFLOW_BAND_GAP, WORKFLOW_BAND_GAP_HSE]),
        (QUERY_OXYGEN, [MATERIAL_SILICA, MATERIAL_OXYGEN], [MATERIAL_OXYGEN, MATERIAL_SILICA]),
        ("SOC", [WORKFLOW_BAND_GAP, "espresso/band_structure_soc.json"], ["espresso/band_structure_soc.json"]),
        (
            "formation_energy",
            FORMATION_ENERGY_CANDIDATES,
            [WORKFLOW_FORMATION_ENERGY, WORKFLOW_DEFECT_FORMATION_ENERGY],
        ),
    ],
)
def test_rank_filenames_ranks_the_intended_match_first(query, filenames, expected_order):
    assert rank_filenames(query, filenames, {}) == expected_order


def test_rank_filenames_decodes_encoded_characters():
    # "/" is stored as "%2F" in filenames, so space groups are searchable as written: "P2_1/c"
    assert rank_filenames("P2_1/c", HAFNIUM_CANDIDATES, {}) == [MATERIAL_HAFNIUM_DIOXIDE_MONOCLINIC]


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
    assert rank_filenames(query_with_extension, candidates, {}) == rank_filenames(query_bare, candidates, {})
    assert rank_filenames(query_with_extension, candidates, {}), "extension-suffixed query must still match"


def test_rank_filenames_rejects_typo_queries():
    assert rank_filenames(QUERY_BAD_GAP, [WORKFLOW_BAND_GAP_HSE, WORKFLOW_BAND_GAP], {}) == []


@pytest.mark.parametrize(
    ("standata", "query", "expected_name_prefix"),
    [
        (Materials, QUERY_OXYGEN, "O2, Oxygen"),
        (Materials, QUERY_TITANIUM_NITRIDE, "TiN, Titanium Nitride"),
        (Materials, QUERY_TIN, "Sn, Tin"),
        (Materials, "tin", "Sn, Tin"),
        (Materials, "Si", "Si, Silicon, FCC"),
        (Materials, "C", "C, Diamond"),
        (Materials, "Hafnium.*MCL", "HfO2, Hafnium IV Oxide, MCL"),
        (Materials, "Silicon.*100.*reconstructed", "Si, Silicon (100) surface (reconstructed)"),
        (Materials, "MoS2 2D", "MoS2, Molybdenum Disulfide, HEX (P-6m2) 2D"),
        (WorkflowStandata, "Valence Band Offset (Block Average)", "Valence Band Offset (Block Average)"),
        (WorkflowStandata, "Quasiparticle", "GW Quasiparticle Energies - BerkeleyGW + QE"),
    ],
)
def test_get_by_name_first_match(standata, query, expected_name_prefix):
    assert standata.get_by_name_first_match(query)["name"].startswith(expected_name_prefix)


@pytest.mark.parametrize(
    ("query", "excluded_name"),
    [
        ("C", "Si, Silicon, FCC (Fd-3m) 3D (Bulk), mp-149"),
        ("tin", "TiN, Titanium Nitride, FCC (Fm-3m) 3D (Bulk), mp-492"),
    ],
)
def test_materials_get_by_name_excludes(query, excluded_name):
    names = [material["name"] for material in Materials.get_by_name(query)]
    assert excluded_name not in names
