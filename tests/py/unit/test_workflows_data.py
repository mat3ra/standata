from types import SimpleNamespace

import pytest
from mat3ra.standata.data.subworkflows import subworkflows_data
from mat3ra.standata.data.workflows import workflows_data
from mat3ra.standata.workflows import WorkflowStandata

APP = SimpleNamespace(ESPRESSO="espresso")
WORKFLOW = SimpleNamespace(
    SEARCH_NAME="band_gap",
    FILENAME="espresso/band_gap.json",
    EXACT_NAME="Band Gap",
    HSE_NAME="Band Gap + DoS - HSE",
)


def test_get_by_name():
    workflow = WorkflowStandata.get_by_name_first_match(WORKFLOW.SEARCH_NAME)
    assert type(workflow) is dict
    assert "name" in workflow
    assert workflow["name"] == WORKFLOW.EXACT_NAME


def test_get_by_categories():
    workflows = WorkflowStandata.get_by_categories(APP.ESPRESSO)
    assert isinstance(workflows, list)
    assert len(workflows) >= 1
    assert isinstance(workflows[0], dict)


def test_get_workflow_data():
    workflow = workflows_data["filesMapByName"][WORKFLOW.FILENAME]
    assert type(workflow) is dict
    assert "name" in workflow
    assert workflow["name"] == WORKFLOW.EXACT_NAME


def test_get_by_name_and_categories():
    workflow = WorkflowStandata.get_by_name_and_categories(WORKFLOW.SEARCH_NAME, APP.ESPRESSO)
    assert type(workflow) is dict
    assert "name" in workflow
    assert APP.ESPRESSO in str(workflow.get("application", {})).lower() or APP.ESPRESSO in str(workflow)


def test_get_as_list():
    workflows_list = WorkflowStandata.get_as_list()
    assert isinstance(workflows_list, list)
    assert len(workflows_list) >= 1
    assert isinstance(workflows_list[0], dict)
    assert "name" in workflows_list[0]


def test_filter_by_application_and_get_by_name():
    workflow = WorkflowStandata.filter_by_application(APP.ESPRESSO).get_by_name_first_match(WORKFLOW.SEARCH_NAME)
    assert type(workflow) is dict
    assert "name" in workflow
    assert workflow["name"] == WORKFLOW.EXACT_NAME
    assert APP.ESPRESSO in str(workflow.get("application", {})).lower()


def _precision_expressions():
    """Both shipped copies of the assign-precision-for-material expression: the standalone
    subworkflow and the one embedded in the workflow a submitted job actually carries."""
    subworkflow = subworkflows_data["filesMapByName"]["espresso/formation_energy.json"]
    workflow = workflows_data["filesMapByName"]["espresso/formation_energy.json"]
    units = list(subworkflow["units"])
    for nested in workflow["subworkflows"]:
        units.extend(nested["units"])

    expressions = [u["value"] for u in units if u["name"] == "assign-precision-for-material"]
    assert len(expressions) == 2, "expected the expression in both shipped copies"
    return expressions


@pytest.mark.parametrize("expression", _precision_expressions())
def test_precision_expression_falls_back_when_kgrid_absent(expression):
    """A unit context only carries a kgrid entry when the grid was explicitly set. On the
    default path the expression must not raise, and must emit the schema defaults for an
    unreported precision -- null is not permitted by core/reusable/formation-energy-contribution."""
    assert eval(expression, {"__builtins__": {}}, {"context": {}}) == {
        "precision_value": -1,
        "precision_metric": "unknown",
    }


@pytest.mark.parametrize("expression", _precision_expressions())
def test_precision_expression_reports_explicitly_set_kgrid(expression):
    context = {"kgrid": {"gridMetricValue": 128, "gridMetricType": "KPPRA"}}

    assert eval(expression, {"__builtins__": {}}, {"context": context}) == {
        "precision_value": 128,
        "precision_metric": "KPPRA",
    }


def test_equation_of_state_volume_loop():
    workflow = WorkflowStandata.find_by_application_and_name(APP.ESPRESSO, "Equation of State")
    assert workflow["application"]["name"] == APP.ESPRESSO
    subworkflow = workflow["subworkflows"][0]
    units = {unit["flowchartId"]: unit for unit in subworkflow["units"]}
    assert units["initial-volume-scale"]["head"]
    assert units["initial-volume-scale"]["value"] == 0.88
    assert units["volume-scale-increment"]["value"] == 0.03
    assert units["number-of-volumes"]["value"] == 9
    assert units["calculate-volume-scale"]["value"] == "INITIAL_VOLUME_SCALE + VOLUME_INDEX * VOLUME_SCALE_INCREMENT"
    assert units["calculate-volume-scale"]["next"] == "volume-energy"
    assert units["volume-energy"]["next"] == "increment-volume-index"
    assert units["increment-volume-index"]["next"] == "continue-volume-sweep"
    assert units["continue-volume-sweep"]["then"] == "calculate-volume-scale"
    assert units["continue-volume-sweep"]["else"] == "volume-sweep-finished"
    assert units["continue-volume-sweep"]["statement"] == "VOLUME_INDEX < NUMBER_OF_VOLUMES"
    assert units["continue-volume-sweep"]["throwException"]
    assert units["volume-energy"]["results"] == [
        {"name": "total_energy"},
        {"name": "material", "kwargs": {"is_initial_structure": True}},
    ]
    template = units["volume-energy"]["input"][0]["template"]
    assert units["volume-energy"]["flavor"]["name"] == "pw_scf_volume_scaled"
    assert template["name"] == "pw_scf_volume_scaled.in"
    total_energy = WorkflowStandata.find_by_application_and_name(APP.ESPRESSO, "Total Energy")
    ordinary_template = total_energy["subworkflows"][0]["units"][0]["input"][0]["template"]
    assert ordinary_template["name"] == "pw_scf.in"
    assert "VOLUME_SCALE" not in ordinary_template["content"]
    assert template["content"].count("VOLUME_SCALE ** (1.0 / 3.0)") == 9


@pytest.mark.parametrize("workflow_path", workflows_data["filesMapByName"])
def test_flowchart_ids_unique(workflow_path):
    workflow = workflows_data["filesMapByName"][workflow_path]
    units = [unit for subworkflow in workflow["subworkflows"] for unit in subworkflow["units"]] + workflow["units"]
    flowchart_ids = [unit["flowchartId"] for unit in units]
    duplicates = {flowchart_id for flowchart_id in flowchart_ids if flowchart_ids.count(flowchart_id) > 1}
    assert not duplicates, f"duplicate flowchartIds {duplicates}: set uniqueFlowchartIds on the repeated subworkflow"


@pytest.mark.parametrize("workflow_path", workflows_data["filesMapByName"])
def test_input_scopes_resolve_within_subworkflow_or_earlier(workflow_path):
    flowchart_ids = []
    for subworkflow in workflows_data["filesMapByName"][workflow_path]["subworkflows"]:
        flowchart_ids += [unit["flowchartId"] for unit in subworkflow["units"]]
        scopes = {item["scope"] for unit in subworkflow["units"] for item in unit.get("input", []) if "scope" in item}
        assert scopes - {"global"} <= set(flowchart_ids)
