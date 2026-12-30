import { expect } from "chai";

import { RelaxationSubworkflowStandata } from "../../src/js";
import { SubworkflowStandata } from "../../src/js/workflow";
import { TAGS } from "../../src/js/workflowBase";

describe("Relaxation Subworkflow Standata", () => {
    const relaxationStandata = new RelaxationSubworkflowStandata();
    const subworkflowStandata = new SubworkflowStandata();

    it("contains exactly the subworkflows tagged as relaxation", () => {
        const expected = subworkflowStandata.findEntitiesByTags(TAGS.RELAXATION);

        expect(expected).to.have.length.greaterThan(0);
        expect(relaxationStandata.getAll()).to.deep.equal(expected);
    });

    ["espresso", "nwchem", "vasp"].forEach((applicationName) => {
        it(`finds the relaxation subworkflow for ${applicationName}`, () => {
            const subworkflow =
                relaxationStandata.getRelaxationSubworkflowByApplication(applicationName);

            expect(subworkflow).to.have.nested.property("application.name", applicationName);
        });
    });

    it("returns the same result as the full subworkflow standata for every application", () => {
        const { application } = SubworkflowStandata.runtimeData.standataConfig.categories;

        application.forEach((applicationName) => {
            expect(
                relaxationStandata.getRelaxationSubworkflowByApplication(applicationName),
                applicationName,
            ).to.deep.equal(
                subworkflowStandata.getRelaxationSubworkflowByApplication(applicationName),
            );
        });
    });

    it("returns undefined for an application without a relaxation subworkflow", () => {
        expect(relaxationStandata.getRelaxationSubworkflowByApplication("python")).to.equal(
            undefined,
        );
    });
});
