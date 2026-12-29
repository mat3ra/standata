# ---------------------------------------------------------------- #
#                                                                  #
#  Plots the band structure that BerkeleyGW Inteqp wrote to        #
#  bandstructure.dat and saves it as band_structure.png.           #
#                                                                  #
#  The number of valence bands is number_val_bands_fine of         #
#  inteqp.inp. If both mean field and GW have a band gap along     #
#  the k-path, each is shifted so that its own valence band        #
#  maximum is at 0 eV. Otherwise (a metal) the absolute energies   #
#  are plotted. The high-symmetry points are the corners of the    #
#  k-path, found the way QE bands.x does: the first and last       #
#  k-points, and every k-point where the path changes direction.   #
#  They are found from the crystal k-points in eqp.dat, which      #
#  have more decimals than the ones in bandstructure.dat.          #
#  They are named from HIGH_SYMMETRY_POINT_LABELS when the number  #
#  of corners matches, else left unnamed.                          #
#                                                                  #
# ---------------------------------------------------------------- #

from mat3ra.notebooks_utils.core.entity.property.band_structure_analysis import (
    align_to_valence_band_maximum,
    get_band_gaps,
    get_high_symmetry_points,
    has_band_gap,
    parse_eqp_crystal_kpoints,
    parse_inteqp_band_structure,
    read_number_of_valence_bands,
)
from mat3ra.notebooks_utils.ipython.entity.property.band_structure_plot import plot_band_structure
from mat3ra.notebooks_utils.ipython.plot._matplotlib import save_matplotlib_figure_as_png

BAND_STRUCTURE_FILE = "bandstructure.dat"
QUASIPARTICLE_ENERGIES_FILE = "eqp.dat"
INTEQP_INPUT_FILE = "inteqp.inp"
PLOT_FILE = "band_structure.png"
PLOT_TITLE = "Band structure: mean field and GW"

# Energy window of the plot (eV), relative to the valence band maximum; a metal is plotted in full
ENERGY_RANGE = (-13.0, 5.0)

# Names of the k-path corners in order: the default FCC k-path (AFLOW, made's reciprocal_paths.json)
# that pw_bands_bgw_wfn_fi gets from KPathFormDataManager. The jump L | U is a straight segment in
# pw.x, so both ends are corners. Edit this list if the k-path is changed.
HIGH_SYMMETRY_POINT_LABELS = ["Γ", "X", "W", "K", "Γ", "L", "U", "W", "L", "U", "X"]

with open(INTEQP_INPUT_FILE) as inteqp_input_file:
    number_of_valence_bands = read_number_of_valence_bands(inteqp_input_file.read())
with open(BAND_STRUCTURE_FILE) as band_structure_file:
    band_structure = parse_inteqp_band_structure(band_structure_file.read())
with open(QUASIPARTICLE_ENERGIES_FILE) as quasiparticle_energies_file:
    crystal_kpoints = parse_eqp_crystal_kpoints(quasiparticle_energies_file.read())

is_gapped = has_band_gap(band_structure, number_of_valence_bands)
if is_gapped:
    for method, band_gap in get_band_gaps(band_structure, number_of_valence_bands).items():
        print(f"{method} band gap along the k-path: {band_gap:.3f} eV")
    band_structure = align_to_valence_band_maximum(band_structure, number_of_valence_bands)
else:
    print("No band gap along the k-path (metal): plotting absolute energies.")

special_points = get_high_symmetry_points(band_structure, HIGH_SYMMETRY_POINT_LABELS, crystal_kpoints)
if len(special_points) != len(HIGH_SYMMETRY_POINT_LABELS):
    print(f"Found {len(special_points)} k-path corners, but {len(HIGH_SYMMETRY_POINT_LABELS)} labels: "
          "marking the corners without names.")

figure = plot_band_structure(
    band_structure,
    special_points,
    ENERGY_RANGE if is_gapped else None,
    PLOT_TITLE,
    show_zero_energy_line=is_gapped,
)
save_matplotlib_figure_as_png(figure, PLOT_FILE)
print(f"Saved {PLOT_FILE}")
