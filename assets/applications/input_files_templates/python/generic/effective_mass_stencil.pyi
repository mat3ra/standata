# ------------------------------------------------------------------ #
# This script writes the k-points of a 27-point cube stencil around  #
# the valence and conduction band edges, in crystal coordinates,      #
# with STENCIL_STEP (1/bohr) along the axes of the bulk's             #
# conventional cell, for the effective-mass tensor script.            #
# Note: This template expects STENCIL_STEP and BULK_BAND_GAP_INDIRECT #
# to be defined in the context, and the pw.x data file in outdir.     #
# ------------------------------------------------------------------ #
import itertools
import json
import xml.etree.ElementTree as ElementTree

import numpy as np
import spglib

# Data From Context
# -----------------
# STENCIL_STEP: the stencil step in 1/bohr.
# BULK_BAND_GAP_INDIRECT: the indirect band gap, whose kpointValence and kpointConduction are the stencil centres.
{% raw %}STENCIL_STEP = {{ STENCIL_STEP }}
BAND_GAP = json.loads(r"""{{ BULK_BAND_GAP_INDIRECT | tojson }}"""){% endraw %}

structure = ElementTree.parse("outdir/__prefix__.save/data-file-schema.xml").find(".//atomic_structure")
lattice = np.array([structure.find(f"cell/a{index}").text.split() for index in (1, 2, 3)], dtype=float)
atoms = structure.findall("atomic_positions/atom")
positions = np.array([atom.text.split() for atom in atoms], dtype=float) @ np.linalg.inv(lattice)
species = np.unique([atom.get("name") for atom in atoms], return_inverse=True)[1]
dataset = spglib.get_symmetry_dataset((lattice, positions, species), symprec=1e-3)
conventional_lattice = np.linalg.inv(dataset.transformation_matrix).T @ lattice
axes = conventional_lattice / np.linalg.norm(conventional_lattice, axis=1)[:, None]
reciprocal = 2 * np.pi * np.linalg.inv(lattice).T

kpoints = []
for kpoint_key in ("kpointValence", "kpointConduction"):
    center = np.array(BAND_GAP[kpoint_key], dtype=float) @ reciprocal
    for offset in itertools.product((-1, 0, 1), repeat=3):
        coordinates = (center + STENCIL_STEP * np.array(offset) @ axes) @ lattice.T / (2 * np.pi)
        kpoints.append({"coordinates": coordinates.tolist(), "weight": 1.0})

# print final values to standard output (STDOUT),
# so that they are put into the context for subsequent units
print(json.dumps({"name": "KPOINTS", "value": kpoints, "scope": "global"}, indent=4))
