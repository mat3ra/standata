import JSONSchemasInterface from "@mat3ra/esse/dist/js/esse/JSONSchemasInterface";
import schemas from "@mat3ra/esse/dist/js/schemas.json";
import type { AssignmentUnitSchema } from "@mat3ra/esse/dist/js/types";
import { expect } from "chai";
import type { JSONSchema7 } from "json-schema";

import type { SubworkflowData } from "../../scripts/processors/utils/createSubworkflow";
import createWorkflow from "../../scripts/processors/utils/createWorkflow";
import { loadYAMLFilesAsMap } from "../../scripts/utils";
import ApplicationRegistry from "../../src/js/ApplicationRegistry";
import StandataDriver from "../../src/js/StandataDriver";

describe("createWorkflow", () => {
    beforeEach(() => {
        JSONSchemasInterface.setSchemas(schemas as JSONSchema7[]);
        ApplicationRegistry.setDriver(new StandataDriver());
    });

    it("gives a subworkflow referenced with uniqueFlowchartIds its own ids, keeps one set in unitConfigs, and points scopes at them", () => {
        const subworkflows = {
            espresso: loadYAMLFilesAsMap<SubworkflowData>("assets/workflows/subworkflows/espresso"),
        };
        const reference = {
            name: "average_electrostatic_potential_find_minima",
            type: "subworkflow" as const,
        };
        const workflow = createWorkflow(
            "espresso",
            {
                name: "Repeated Subworkflow",
                units: [
                    { ...reference, config: { attributes: { name: "Plain" } } },
                    {
                        ...reference,
                        uniqueFlowchartIds: true,
                        config: { attributes: { name: "Kept" } },
                        unitConfigs: [
                            {
                                index: 0,
                                type: "executionBuilder",
                                config: { attributes: { flowchartId: "python-find-extrema-kept" } },
                            },
                        ],
                    },
                    {
                        ...reference,
                        uniqueFlowchartIds: true,
                        config: { attributes: { name: "Generated" } },
                    },
                ],
            },
            subworkflows,
        );

        const [plain, kept, generated] = workflow.subworkflows.map(
            (subworkflow) => subworkflow.units as AssignmentUnitSchema[],
        );
        expect(plain[0].flowchartId).to.equal("python-find-extrema");
        expect(kept[0].flowchartId).to.equal("python-find-extrema-kept");
        expect(kept[1].input[0].scope).to.equal("python-find-extrema-kept");
        expect(generated[1].input[0].scope).to.equal(generated[0].flowchartId);
        expect(generated[0].flowchartId).to.not.be.oneOf([
            "python-find-extrema",
            "python-find-extrema-kept",
        ]);
        const flowchartIds = [...workflow.units, ...plain, ...kept, ...generated].map(
            (unit) => unit.flowchartId,
        );
        expect(new Set(flowchartIds).size).to.equal(flowchartIds.length);
    });
});
