import JSONSchemasInterface from "@mat3ra/esse/dist/js/esse/JSONSchemasInterface";
import schemas from "@mat3ra/esse/dist/js/schemas.json";
import type { AssignmentUnitSchema } from "@mat3ra/esse/dist/js/types";
import { expect } from "chai";
import type { JSONSchema7 } from "json-schema";

import createWorkflow from "../../scripts/processors/utils/createWorkflow";
import ApplicationRegistry from "../../src/js/ApplicationRegistry";
import StandataDriver from "../../src/js/StandataDriver";

const SUBWORKFLOWS = {
    python: {
        source_and_reader: {
            name: "Source And Reader",
            application: { name: "python", version: "3.10.13" },
            method: { name: "UnknownMethod" as const },
            model: { name: "UnknownModel" as const },
            units: [
                {
                    type: "assignment" as const,
                    config: { name: "Source", operand: "X", value: "1", flowchartId: "source" },
                },
                {
                    type: "assignment" as const,
                    config: {
                        name: "Reader",
                        operand: "Y",
                        value: "X",
                        input: [{ name: "X", scope: "source" }],
                    },
                },
            ],
        },
    },
};

describe("createWorkflow", () => {
    it("gives a subworkflow referenced with uniqueFlowchartIds its own ids, keeps one set in unitConfigs, and points scopes at them", () => {
        JSONSchemasInterface.setSchemas(schemas as JSONSchema7[]);
        ApplicationRegistry.setDriver(new StandataDriver());
        const reference = { name: "source_and_reader", type: "subworkflow" as const };
        const workflow = createWorkflow(
            "python",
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
                                type: "assignment",
                                config: { attributes: { flowchartId: "source-kept" } },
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
            SUBWORKFLOWS,
        );

        const [plain, kept, generated] = workflow.subworkflows.map(
            (subworkflow) => subworkflow.units as AssignmentUnitSchema[],
        );
        expect(plain[0].flowchartId).to.equal("source");
        expect(kept[0].flowchartId).to.equal("source-kept");
        expect(kept[1].input[0].scope).to.equal("source-kept");
        expect(generated[1].input[0].scope).to.equal(generated[0].flowchartId);
        expect(generated[0].flowchartId).to.not.be.oneOf(["source", "source-kept"]);
        const flowchartIds = [...workflow.units, ...plain, ...kept, ...generated].map(
            (unit) => unit.flowchartId,
        );
        expect(new Set(flowchartIds).size).to.equal(flowchartIds.length);
    });
});
