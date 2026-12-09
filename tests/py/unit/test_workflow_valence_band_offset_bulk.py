import contextlib
import io
import json
from pathlib import Path

import jinja2
import numpy as np
import pytest
from mat3ra.standata.data.workflows import workflows_data

FIXTURES_DIRECTORY = Path(__file__).parent.parent / "fixtures"
# workflow: (the operands its units set from the job's local scope, its calc subworkflow, the operands of its results)
CHAIN_BY_WORKFLOW = {
    "valence_band_offset_bulk": (
        ["array_from_context", "AVG_ESP_LEFT", "AVG_ESP_RIGHT"],
        "Calculate VBO",
        ["VALENCE_BAND_OFFSET"],
    ),
    "schottky_barrier_bulk": (
        ["array_from_context", "BAND_GAP_INDIRECT", "VBM", "AVG_ESP_SEMICONDUCTOR", "AVG_ESP_METAL"],
        "Calculate Schottky Barrier",
        ["SCHOTTKY_BARRIER_P", "SCHOTTKY_BARRIER_N"],
    ),
}
# The job's local scope keys, by the (subworkflow, unit) the workflows read them from: in the Schottky workflow SiO2
# is the semiconductor, and the HfO2 bulk's Fermi energy (its pw_scf) stands in for the metal's.
FIXTURE_KEY_BY_UNIT = {
    ("BS + Avg ESP (Interface Left)", "average ESP"): "average-electrostatic-potential-left",
    ("BS + Avg ESP (Interface Right)", "average ESP"): "average-electrostatic-potential-right",
    ("BS + Avg ESP (Semiconductor)", "pw_bands"): "pw-bands-calculate-band-gap-left",
    ("BS + Avg ESP (Semiconductor)", "average ESP"): "average-electrostatic-potential-left",
    ("Avg ESP (Metal)", "average ESP"): "average-electrostatic-potential-right",
    ("Avg ESP (Metal)", "pw_scf"): "b89d6348-3915-5c24-9fbb-350bc98ac708",
}
MONOCLINIC_HAFNIA_SCOPE_NAME = "valence_band_offset_bulk_monoclinic_hafnia_scope.json"
# (workflow, scope of an interface job and its two bulks, the units the interface's basis is given in): results.
# Profiles every 38th (interface) / 300th (bulks) sample. Job cTZuQ9ek4x66jAHus: SiO2/HfO2 (001), monoclinic HfO2
# with c tilted from the a, b normal, where the window still sees the tilt. Job hsL9EbbRCurri3vBw: Si/SiO2, Si holds
# no element of its own.
RESULT_BY_SCOPE = {
    ("valence_band_offset_bulk", MONOCLINIC_HAFNIA_SCOPE_NAME, "crystal"): (0.6888,),
    ("valence_band_offset_bulk", MONOCLINIC_HAFNIA_SCOPE_NAME, "cartesian"): (0.6888,),
    ("valence_band_offset_bulk", "valence_band_offset_bulk_silicon_silica_scope.json", "crystal"): (3.5245,),
    ("schottky_barrier_bulk", MONOCLINIC_HAFNIA_SCOPE_NAME, "crystal"): (2.0725, 3.2494),
}
PUBLISHED_RESULTS_BY_OPERAND = {
    ("valence_band_offset_bulk", "VALENCE_BAND_OFFSET"): ["valence_band_offset"],
    ("schottky_barrier_bulk", "SCHOTTKY_BARRIER_P"): ["schottky_barrier_height_p"],
    ("schottky_barrier_bulk", "SCHOTTKY_BARRIER_N"): ["schottky_barrier_height_n"],
}


def _evaluate(unit, scope, local_scope):
    """Value of an assignment unit on the global scope, its inputs read from the local scope."""
    inputs = {item["name"]: local_scope[item["scope"]][item["name"]] for item in unit.get("input", [])}
    return eval(unit["value"], {"np": np, "json": json}, {**scope, **inputs})


def _get_units_by_subworkflow(workflow_name):
    """The workflow's units, by subworkflow name."""
    subworkflows = workflows_data["filesMapByName"][f"espresso/{workflow_name}.json"]["subworkflows"]
    return {subworkflow["name"]: subworkflow["units"] for subworkflow in subworkflows}


def _get_scope_with_local_data(units_by_subworkflow, local_scope_operands, scope_name, basis_units):
    """The job's global scope, the interface's basis in the given units, after the units that read the local scope;
    and the local scope, its mapped keys also under the flowchartIds of the workflow's units."""
    job_scope = json.loads((FIXTURES_DIRECTORY / scope_name).read_text())["scope"]
    local_scope = dict(job_scope["local"])
    scope = dict(job_scope["global"])
    basis, lattice_vectors = scope["INTERFACE"]["basis"], scope["INTERFACE"]["lattice"]["vectors"]
    if basis["units"] != basis_units:
        cell = [lattice_vectors[axis] for axis in "abc"]
        for coordinate in basis["coordinates"]:
            coordinate["value"] = (np.array(coordinate["value"]) @ cell).tolist()
        basis["units"] = basis_units
    for subworkflow_name, units in units_by_subworkflow.items():
        for unit in units:
            if (subworkflow_name, unit["name"]) in FIXTURE_KEY_BY_UNIT:
                local_scope[unit["flowchartId"]] = local_scope[FIXTURE_KEY_BY_UNIT[(subworkflow_name, unit["name"])]]
            if unit.get("operand") in local_scope_operands:
                scope[unit["operand"]] = _evaluate(unit, scope, local_scope)
    return scope, local_scope


def _run_template(find_unit, scope):
    """STDOUT of the unit's template, rendered as the web-app (raw blocks) and then rupy (the scope) render it."""
    template = next(
        item["template"]["content"] for item in find_unit["input"] if item["template"]["name"].endswith(".py")
    )
    stdout = io.StringIO()
    with contextlib.redirect_stdout(stdout):
        exec(jinja2.Template(jinja2.Template(template).render()).render(**scope), {})
    return stdout.getvalue()


@pytest.mark.parametrize("workflow_scope_name_and_basis_units, expected", RESULT_BY_SCOPE.items())
def test_calc_subworkflow_result(workflow_scope_name_and_basis_units, expected):
    workflow_name, scope_name, basis_units = workflow_scope_name_and_basis_units
    local_scope_operands, calc_subworkflow_name, result_operands = CHAIN_BY_WORKFLOW[workflow_name]
    units_by_subworkflow = _get_units_by_subworkflow(workflow_name)
    scope, local_scope = _get_scope_with_local_data(units_by_subworkflow, local_scope_operands, scope_name, basis_units)
    find_unit, averages_unit = units_by_subworkflow["Find ESP Block Averages"]
    local_scope[find_unit["flowchartId"]] = {"STDOUT": _run_template(find_unit, scope)}
    scope[averages_unit["operand"]] = _evaluate(averages_unit, scope, local_scope)
    for unit in units_by_subworkflow[calc_subworkflow_name]:
        scope[unit["operand"]] = _evaluate(unit, scope, local_scope)
    assert tuple(scope[operand] for operand in result_operands) == pytest.approx(expected, abs=1e-4)


@pytest.mark.parametrize("workflow_name_and_operand, expected_results", PUBLISHED_RESULTS_BY_OPERAND.items())
def test_calc_subworkflow_publishes_result_properties(workflow_name_and_operand, expected_results):
    workflow_name, operand = workflow_name_and_operand
    calc_units = _get_units_by_subworkflow(workflow_name)[CHAIN_BY_WORKFLOW[workflow_name][1]]
    unit = next(unit for unit in calc_units if unit.get("operand") == operand)
    assert [result["name"] for result in unit["results"]] == expected_results


@pytest.mark.parametrize(
    "right_bulk_is_left_bulk, left_bulk_c_factor, message",
    [(True, 1, "same elements"), (False, 10, r"inside \(0, 1\)")],
)
def test_find_block_averages_rejects_bulks_it_cannot_place(right_bulk_is_left_bulk, left_bulk_c_factor, message):
    units_by_subworkflow = _get_units_by_subworkflow("valence_band_offset_bulk")
    scope, _ = _get_scope_with_local_data(
        units_by_subworkflow, ["array_from_context"], MONOCLINIC_HAFNIA_SCOPE_NAME, "crystal"
    )
    if right_bulk_is_left_bulk:
        scope["BULK_RIGHT"] = scope["BULK_LEFT"]
    scope["BULK_LEFT"]["lattice"]["c"] *= left_bulk_c_factor
    with pytest.raises(ValueError, match=message):
        _run_template(units_by_subworkflow["Find ESP Block Averages"][0], scope)
