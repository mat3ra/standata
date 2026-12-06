# ---------------------------------------------------------------- #
#                                                                  #
#  Plots the band structure that BerkeleyGW Inteqp wrote to        #
#  bandstructure.dat and saves it as band_structure.png.           #
#                                                                  #
#  The mean-field and GW bands are each shifted so that their own  #
#  valence band maximum is at 0 eV. The high-symmetry points are   #
#  the corners of the k-path, found the way QE bands.x does: the   #
#  first and last k-points, and every k-point where the path       #
#  changes direction. They are named from HIGH_SYMMETRY_POINT_     #
#  LABELS when the number of corners matches, else left unnamed.   #
#                                                                  #
# ---------------------------------------------------------------- #

from mat3ra.notebooks_utils.core.entity.property.band_structure_analysis import (
    align_to_valence_band_maximum,
    get_band_gaps,
    get_high_symmetry_points,
    parse_inteqp_band_structure,
)
from mat3ra.notebooks_utils.ipython.entity.property.band_structure_plot import plot_band_structure
from mat3ra.notebooks_utils.ipython.plot._matplotlib import save_matplotlib_figure_as_png

BAND_STRUCTURE_FILE = "bandstructure.dat"
PLOT_FILE = "band_structure.png"
PLOT_TITLE = "Band structure: mean field and GW"

# Number of occupied bands: must equal number_val_bands_fine in inteqp.inp
NUMBER_OF_VALENCE_BANDS = 4

# Energy window of the plot (eV), relative to the valence band maximum
ENERGY_RANGE = (-13.0, 5.0)

# Names of the k-path corners in order: the default FCC k-path (AFLOW, made's reciprocal_paths.json)
# that pw_bands_bgw_wfn_fi gets from KPathFormDataManager. The jump L | U is a straight segment in
# pw.x, so both ends are corners. Edit this list if the k-path is changed.
HIGH_SYMMETRY_POINT_LABELS = ["Γ", "X", "W", "K", "Γ", "L", "U", "W", "L", "U", "X"]

with open(BAND_STRUCTURE_FILE) as band_structure_file:
    band_structure = parse_inteqp_band_structure(band_structure_file.read())
band_structure = align_to_valence_band_maximum(band_structure, NUMBER_OF_VALENCE_BANDS)

for method, band_gap in get_band_gaps(band_structure, NUMBER_OF_VALENCE_BANDS).items():
    print(f"{method} band gap along the k-path: {band_gap:.3f} eV")

special_points = get_high_symmetry_points(band_structure, HIGH_SYMMETRY_POINT_LABELS)
if len(special_points) != len(HIGH_SYMMETRY_POINT_LABELS):
    print(f"Found {len(special_points)} k-path corners, but {len(HIGH_SYMMETRY_POINT_LABELS)} labels: "
          "marking the corners without names.")

figure = plot_band_structure(band_structure, special_points, ENERGY_RANGE, PLOT_TITLE)
save_matplotlib_figure_as_png(figure, PLOT_FILE)
print(f"Saved {PLOT_FILE}")
