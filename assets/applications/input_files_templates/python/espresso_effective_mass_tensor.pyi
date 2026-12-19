# ------------------------------------------------------------------ #
# This script finds the effective masses at the valence and           #
# conduction band edges from a pw.x run on the 27-point cube stencils #
# of effective_mass_stencil, and the Richardson constants for an      #
# interface normal to the given Miller indices of the bulk's          #
# conventional cell (Crowell's sum over the valley star).             #
# A band edge held by one band gets its mass tensor; bands degenerate #
# at an edge each get the density-of-states mass of their curvatures  #
# along the 13 stencil directions (26-point Lebedev weights).         #
# Note: This template expects STENCIL_STEP, BULK_BAND_GAP_INDIRECT    #
# and INTERFACE_MILLER_INDICES to be defined in the context.          #
# ------------------------------------------------------------------ #
import itertools
import json
import xml.etree.ElementTree as ElementTree

import numpy as np
import spglib

DEGENERACY_TOLERANCE = 1e-3 / 27.211386  # Hartree
SYMMETRY_TOLERANCE = 1e-3
LEBEDEV_WEIGHTS = (1 / 21, 4 / 105, 27 / 840)  # by the number of nonzero components of a direction
# the Lebedev nodes are on orthogonal axes: the conventional cell of a cubic-like lattice

# Data From Context
# -----------------
# STENCIL_STEP: the stencil step in 1/bohr.
# BULK_BAND_GAP_INDIRECT: the indirect band gap, whose kpointValence and kpointConduction are the stencil centres.
# INTERFACE_MILLER_INDICES: the interface plane in the bulk's conventional cell.
{% raw %}STENCIL_STEP = {{ STENCIL_STEP }}
BAND_GAP = json.loads(r"""{{ BULK_BAND_GAP_INDIRECT | tojson }}""")
MILLER_INDICES = {{ INTERFACE_MILLER_INDICES | tojson }}{% endraw %}

# Read the Stencil Run
# --------------------
root = ElementTree.parse("outdir/__prefix__.save/data-file-schema.xml").getroot()
structure = root.find(".//atomic_structure")
lattice = np.array([structure.find(f"cell/a{index}").text.split() for index in (1, 2, 3)], dtype=float)
atoms = structure.findall("atomic_positions/atom")
positions = np.array([atom.text.split() for atom in atoms], dtype=float) @ np.linalg.inv(lattice)
species = np.unique([atom.get("name") for atom in atoms], return_inverse=True)[1]
dataset = spglib.get_symmetry_dataset((lattice, positions, species), symprec=SYMMETRY_TOLERANCE)
conventional_lattice = np.linalg.inv(dataset.transformation_matrix).T @ lattice
axes = conventional_lattice / np.linalg.norm(conventional_lattice, axis=1)[:, None]
reciprocal = 2 * np.pi * np.linalg.inv(lattice).T

occupied_bands = int(float(root.find(".//band_structure/nelec").text)) // 2
states_per_band = 2 if root.find(".//band_structure/noncolin").text == "true" else 1
states = root.findall(".//band_structure/ks_energies")
kpoints = np.array([state.find("k_point").text.split() for state in states], dtype=float)
kpoints *= 2 * np.pi / float(structure.get("alat"))
energies = np.array([state.find("eigenvalues").text.split() for state in states], dtype=float)
# spinor states come in Kramers pairs, split at k without inversion: one band is a pair's mean
energies = energies.reshape(len(states), -1, states_per_band).mean(axis=2)

normal = np.array(MILLER_INDICES, dtype=float) @ np.linalg.inv(conventional_lattice).T
normal /= np.linalg.norm(normal)

# Effective Masses and Richardson Constants
# -----------------------------------------
offsets = list(itertools.product((-1, 0, 1), repeat=3))
directions = [offset for offset in offsets if offset > (0, 0, 0)]
weights = np.array([LEBEDEV_WEIGHTS[np.count_nonzero(direction) - 1] for direction in directions])
weights /= weights.sum()
unit_vectors = [tuple(vector) for vector in np.eye(3, dtype=int)]
effective_masses = []
richardson_constants = {}
for band_type, kpoint_key, edge_band_index, carrier_sign in (
    ("valence", "kpointValence", occupied_bands - 1, -1),
    ("conduction", "kpointConduction", occupied_bands, 1),
):
    center = np.array(BAND_GAP[kpoint_key], dtype=float) @ reciprocal
    energy_at = {
        offset: energies[np.argmin(np.linalg.norm(kpoints - center - STENCIL_STEP * np.array(offset) @ axes, axis=1))]
        for offset in offsets
    }
    second_differences = {
        direction: carrier_sign * (energy_at[direction] + energy_at[tuple(-np.array(direction))] - 2 * energy_at[(0, 0, 0)])
        for direction in directions
    }
    degenerate_bands = np.flatnonzero(
        np.abs(energy_at[(0, 0, 0)] - energy_at[(0, 0, 0)][edge_band_index]) < DEGENERACY_TOLERANCE
    )

    star_rotations = []
    star_kpoints = []
    for rotation in dataset.rotations:
        cartesian_rotation = lattice.T @ rotation @ np.linalg.inv(lattice.T)
        for time_reversal in (1, -1):
            star_kpoint = time_reversal * (cartesian_rotation @ center) @ lattice.T / (2 * np.pi)
            if all(np.abs((star_kpoint - kpoint + 0.5) % 1 - 0.5).max() > SYMMETRY_TOLERANCE for kpoint in star_kpoints):
                star_kpoints.append(star_kpoint)
                star_rotations.append(cartesian_rotation)

    richardson_constant = 0
    for band_index in degenerate_bands:
        entry = {"type": band_type, "bandIndex": int(band_index) * states_per_band + 1, "kpoint": BAND_GAP[kpoint_key]}
        if len(degenerate_bands) > 1:
            masses = np.array([
                (STENCIL_STEP * np.linalg.norm(np.array(direction) @ axes)) ** 2 / second_differences[direction][band_index]
                for direction in directions
            ])
            density_of_states_mass = (weights @ masses**1.5) ** (2 / 3)
            entry["masses"] = [density_of_states_mass] * 3
            richardson_constant += density_of_states_mass * len(star_rotations)
        else:
            hessian = np.diag([second_differences[unit_vector][band_index] for unit_vector in unit_vectors])
            for row_index, column_index in itertools.combinations(range(3), 2):
                plus = tuple(np.add(unit_vectors[row_index], unit_vectors[column_index]))
                minus = tuple(np.subtract(unit_vectors[row_index], unit_vectors[column_index]))
                hessian[row_index, column_index] = hessian[column_index, row_index] = (second_differences[plus][band_index] - second_differences[minus][band_index]) / 4
            inverse_mass = np.linalg.inv(axes) @ (hessian / STENCIL_STEP**2) @ np.linalg.inv(axes).T
            inverse_masses, principal_directions = np.linalg.eigh(inverse_mass)
            entry["masses"] = (1 / inverse_masses).tolist()
            entry["directions"] = principal_directions.T.tolist()
            for rotation in star_rotations:
                normal_inverse_mass = normal @ rotation @ inverse_mass @ rotation.T @ normal
                richardson_constant += np.sqrt(normal_inverse_mass / np.linalg.det(inverse_mass))
        effective_masses.append(entry)
    richardson_constants[band_type] = richardson_constant

# print final values to standard output (STDOUT),
# so that they can be read by a subsequent assignment unit (using value=STDOUT)
print(json.dumps({"effective_mass": effective_masses, "richardson_constants": richardson_constants}, indent=4))
