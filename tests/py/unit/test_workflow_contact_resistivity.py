import itertools
import json
import subprocess
import sys
from pathlib import Path
from xml.etree import ElementTree

import jinja2
import numpy as np
import pytest
from mat3ra.standata.data.workflows import workflows_data

WORKFLOW_FILENAME = "espresso/contact_resistivity.json"
DATA_FILE_FIXTURE = Path(__file__).parent.parent / "fixtures" / "effective_mass_silicon_data_file_schema.xml"
DATA_FILE_PATH = Path("outdir/__prefix__.save/data-file-schema.xml")

STENCIL_STEP = 0.01
# Si: VBM at Gamma, CBM at 0.84 X; X is (0.5, 0.5, 0) in the fixture cell, along a cube edge of its conventional cell
BULK_BAND_GAP_INDIRECT = {"kpointValence": [0.0, 0.0, 0.0], "kpointConduction": [0.42, 0.42, 0.0]}
CONVENTIONAL_FROM_PRIMITIVE_FCC = [[-1, 1, 1], [1, -1, 1], [1, 1, -1]]
SCOPE = {
    "STENCIL_STEP": STENCIL_STEP,
    "BULK_BAND_GAP_INDIRECT": BULK_BAND_GAP_INDIRECT,
    "INTERFACE_MILLER_INDICES": [0, 0, 1],
}

# Model bands (Hartree, m0): two deep bands, a light and a heavy hole isotropic and degenerate at Gamma, one conduction
# band with an ellipsoidal valley at the CBM, one band above. Spinor states split by SPIN_SPLITTING * k_x.
DEEP_BAND_ENERGIES = (-0.5, -0.4)
HOLE_MASSES = (0.16, 0.54)
LONGITUDINAL_MASS, TRANSVERSE_MASS = 0.92, 0.19
CONDUCTION_BAND_MINIMUM_ENERGY = 0.02
UPPER_BAND_ENERGY = 0.3
SPIN_SPLITTING = 1e-3
ELECTRONS_NUMBER = 8
EXPECTED_MASSES_BY_TYPE = {
    "valence": [[mass] * 3 for mass in HOLE_MASSES],
    "conduction": [[TRANSVERSE_MASS, TRANSVERSE_MASS, LONGITUDINAL_MASS]],
}
# Crowell's sum: six <100> valleys on a (001) plane give 2 m_t + 4 sqrt(m_l m_t); Gamma holes add their masses
EXPECTED_RICHARDSON_CONSTANTS = {"valence": 0.70, "conduction": 2.0524}

PREVIOUS_SCOPE = {"SCHOTTKY_BARRIER_P": 0.45, "SCHOTTKY_BARRIER_N": 0.67}
TENSOR_STDOUT = json.dumps({"effective_mass": [], "richardson_constants": EXPECTED_RICHARDSON_CONSTANTS})
# TEMPERATURE override (the workflow's 300 K, or 350 K): (rho_c p, rho_c n) in Ohm cm^2,
# k_B / (q A* T) exp(phi_B / (k_B T)) with A* = 120.17 A/(cm^2 K^2) * RICHARDSON_CONSTANT
CONTACT_RESISTIVITIES_BY_TEMPERATURE = {None: (0.123887, 209.748), "350": (0.00883335, 4.43427)}
PUBLISHED_RESULTS_BY_OPERAND = {
    "EFFECTIVE_MASS": ["effective_mass"],
    "SPECIFIC_CONTACT_RESISTIVITY_P": ["specific_contact_resistivity_p"],
    "SPECIFIC_CONTACT_RESISTIVITY_N": ["specific_contact_resistivity_n"],
}


def _get_units_by_subworkflow():
    """The Contact Resistivity workflow's units, by subworkflow name."""
    subworkflows = workflows_data["filesMapByName"][WORKFLOW_FILENAME]["subworkflows"]
    return {subworkflow["name"]: subworkflow["units"] for subworkflow in subworkflows}


def _run_template(unit, scope, directory):
    """STDOUT of the unit's template, rendered as the web-app (raw blocks) and then rupy (the scope) render it, run
    in the job directory."""
    template = next(item["template"]["content"] for item in unit["input"] if item["template"]["name"].endswith(".py"))
    script = jinja2.Template(jinja2.Template(template).render()).render(**scope)
    return subprocess.run(
        [sys.executable, "-c", script], cwd=directory, capture_output=True, text=True, check=True
    ).stdout


def _write_data_file(directory, kpoints, states_per_band):
    """The fixture cell with the model bands at the given crystal k-points, as pw.x writes them."""
    root = ElementTree.parse(DATA_FILE_FIXTURE).getroot()
    structure = root.find(".//atomic_structure")
    lattice = np.array([structure.find(f"cell/a{index}").text.split() for index in (1, 2, 3)], dtype=float)
    alat = float(structure.get("alat"))
    reciprocal = 2 * np.pi * np.linalg.inv(lattice).T
    valley_center = np.array(BULK_BAND_GAP_INDIRECT["kpointConduction"]) @ reciprocal
    valley_axis = valley_center / np.linalg.norm(valley_center)
    band_structure = root.find(".//band_structure")
    band_structure.find("noncolin").text = "true" if states_per_band == 2 else "false"
    for kpoint in kpoints:
        cartesian_kpoint = np.array(kpoint["coordinates"]) @ reciprocal
        displacement = cartesian_kpoint - valley_center
        longitudinal_displacement = displacement @ valley_axis
        band_energies = [
            *DEEP_BAND_ENERGIES,
            *[-cartesian_kpoint @ cartesian_kpoint / (2 * mass) for mass in HOLE_MASSES],
            CONDUCTION_BAND_MINIMUM_ENERGY
            + longitudinal_displacement**2 / (2 * LONGITUDINAL_MASS)
            + (displacement @ displacement - longitudinal_displacement**2) / (2 * TRANSVERSE_MASS),
            UPPER_BAND_ENERGY,
        ]
        splitting = SPIN_SPLITTING * cartesian_kpoint[0] * (states_per_band - 1)
        states = sorted(energy + sign * splitting for energy in band_energies for sign in (-1, 1)[:states_per_band])
        ks_energies = ElementTree.SubElement(band_structure, "ks_energies")
        ElementTree.SubElement(ks_energies, "k_point").text = " ".join(
            f"{value:.15e}" for value in cartesian_kpoint * alat / (2 * np.pi)
        )
        ElementTree.SubElement(ks_energies, "eigenvalues").text = " ".join(f"{value:.15e}" for value in states)
    (directory / DATA_FILE_PATH).parent.mkdir(parents=True, exist_ok=True)
    ElementTree.ElementTree(root).write(directory / DATA_FILE_PATH)
    return lattice, reciprocal


def _get_stencil_kpoints(directory):
    """KPOINTS the stencil unit writes for the cell of the job directory's data file."""
    stencil_unit = _get_units_by_subworkflow()["Effective Mass Stencil"][0]
    return json.loads(_run_template(stencil_unit, SCOPE, directory))["value"]


def test_stencil_is_a_cartesian_cube_along_conventional_axes(tmp_path):
    lattice, reciprocal = _write_data_file(tmp_path, [], 1)
    kpoints = _get_stencil_kpoints(tmp_path)
    conventional_lattice = np.array(CONVENTIONAL_FROM_PRIMITIVE_FCC) @ lattice
    axes = conventional_lattice / np.linalg.norm(conventional_lattice, axis=1)[:, None]
    coordinates = np.array([kpoint["coordinates"] for kpoint in kpoints]).reshape(2, 27, 3)
    for kpoint_key, edge_coordinates in zip(("kpointValence", "kpointConduction"), coordinates):
        center = np.array(BULK_BAND_GAP_INDIRECT[kpoint_key]) @ reciprocal
        offsets = (edge_coordinates @ reciprocal - center) @ axes.T / STENCIL_STEP
        assert np.allclose(offsets, np.round(offsets), atol=1e-6)
        assert sorted(map(tuple, np.round(offsets).astype(int))) == sorted(itertools.product((-1, 0, 1), repeat=3))


@pytest.mark.parametrize("states_per_band", [1, 2])
def test_tensor_masses_and_richardson_constants(tmp_path, states_per_band):
    _write_data_file(tmp_path, [], 1)
    _write_data_file(tmp_path, _get_stencil_kpoints(tmp_path), states_per_band)
    tensor_unit = _get_units_by_subworkflow()["Effective Mass Tensor"][0]
    result = json.loads(_run_template(tensor_unit, SCOPE, tmp_path))
    masses_by_type = {
        band_type: [sorted(entry["masses"]) for entry in result["effective_mass"] if entry["type"] == band_type]
        for band_type in EXPECTED_MASSES_BY_TYPE
    }
    for band_type, expected_masses in EXPECTED_MASSES_BY_TYPE.items():
        assert np.array(masses_by_type[band_type]) == pytest.approx(np.array(expected_masses), rel=1e-4)
    assert result["richardson_constants"] == pytest.approx(EXPECTED_RICHARDSON_CONSTANTS, abs=1e-4)
    assert [entry["bandIndex"] for entry in result["effective_mass"]] == {1: [3, 4, 5], 2: [5, 7, 9]}[states_per_band]


@pytest.mark.parametrize("temperature, expected", CONTACT_RESISTIVITIES_BY_TEMPERATURE.items())
def test_contact_resistivity_chain(temperature, expected):
    units_by_subworkflow = _get_units_by_subworkflow()
    tensor_unit, *richardson_units = units_by_subworkflow["Effective Mass Tensor"]
    local_scope = {tensor_unit["flowchartId"]: {"STDOUT": TENSOR_STDOUT}}
    scope = dict(PREVIOUS_SCOPE)
    for unit in richardson_units + units_by_subworkflow["Calculate Contact Resistivity"]:
        inputs = {item["name"]: local_scope[item["scope"]][item["name"]] for item in unit.get("input", [])}
        value = temperature if unit["operand"] == "TEMPERATURE" and temperature else unit["value"]
        scope[unit["operand"]] = eval(value, {"np": np, "json": json}, {**scope, **inputs})
    resistivities = (scope["SPECIFIC_CONTACT_RESISTIVITY_P"], scope["SPECIFIC_CONTACT_RESISTIVITY_N"])
    assert resistivities == pytest.approx(expected, rel=1e-5)


@pytest.mark.parametrize("operand, expected_results", PUBLISHED_RESULTS_BY_OPERAND.items())
def test_publishes_result_properties(operand, expected_results):
    units = [unit for units in _get_units_by_subworkflow().values() for unit in units]
    unit = next(unit for unit in units if unit.get("operand") == operand)
    assert [result["name"] for result in unit["results"]] == expected_results
