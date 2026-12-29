import { expect } from "chai";

import { WorkflowStandata } from "../../src/js/workflow";

type Subworkflow = {
    name: string;
    application: { name: string };
    units: { name: string }[];
};

describe("BerkeleyGW Workflows", () => {
    const gwWorkflow = new WorkflowStandata().findByApplicationAndName(
        "berkeleygw",
        "GW Quasiparticle Energies - BerkeleyGW + QE",
    ) as unknown as { subworkflows: Subworkflow[] };
    const { subworkflows } = gwWorkflow;
    const unitNames = (subworkflowName: string) =>
        subworkflows
            .find((subworkflow) => subworkflow.name === subworkflowName)
            ?.units.map((unit) => unit.name);

    it("runs the mean field, GW, the Inteqp input links and Inteqp in order", () => {
        expect(subworkflows.map((subworkflow) => subworkflow.name)).to.deep.equal([
            "Mean-field (Quantum ESPRESSO)",
            "GW (BerkeleyGW)",
            "Inteqp inputs",
            "GW band structure (BerkeleyGW)",
            "Plot band structure",
        ]);
        expect(subworkflows.map((subworkflow) => subworkflow.application.name)).to.deep.equal([
            "espresso",
            "berkeleygw",
            "shell",
            "berkeleygw",
            "python",
        ]);
    });

    // Each pw2bgw.x conversion reads outdir, which the next bands run overwrites, so it must
    // directly follow the bands run it converts.
    it("converts each set of bands before the next bands run, ending with the k-path for WFN_fi", () => {
        expect(unitNames("Mean-field (Quantum ESPRESSO)")).to.deep.equal([
            "pw_scf",
            "pw_bands_bgw_wfn",
            "pw2bgw_wfn",
            "pw2bgw_wfn_inner",
            "pw_bands_bgw_wfnq",
            "pw2bgw_wfnq",
            "pw_bands_bgw_wfn_fi",
            "pw2bgw_wfn_fi",
        ]);
    });

    it("returns the mean-field band structure from the k-path bands run", () => {
        const fineBandsUnit = subworkflows
            .find((subworkflow) => subworkflow.name === "Mean-field (Quantum ESPRESSO)")
            ?.units.find((unit) => unit.name === "pw_bands_bgw_wfn_fi") as unknown as {
            results: object[];
        };
        expect(fineBandsUnit.results).to.deep.include({ name: "band_structure" });
    });

    it("returns the GW band structure and its Fermi energy from Inteqp", () => {
        const inteqpUnit = subworkflows
            .find((subworkflow) => subworkflow.name === "GW band structure (BerkeleyGW)")
            ?.units.find((unit) => unit.name === "inteqp") as unknown as { results: object[] };
        expect(inteqpUnit.results).to.deep.include({ name: "band_structure" });
        // The web application aligns a band structure to the fermi_energy of its own subworkflow
        expect(inteqpUnit.results).to.deep.include({ name: "fermi_energy" });
    });

    it("links the Sigma outputs before Inteqp runs", () => {
        expect(unitNames("GW (BerkeleyGW)")).to.deep.equal(["epsilon", "sigma"]);
        expect(unitNames("Inteqp inputs")).to.deep.equal(["berkeleygw_link_inteqp_inputs"]);
        expect(unitNames("GW band structure (BerkeleyGW)")).to.deep.equal(["inteqp"]);
    });

    it("plots the band structure last and returns the PNG as an image", () => {
        const plotUnit = subworkflows.find(
            (subworkflow) => subworkflow.name === "Plot band structure",
        )?.units[0] as unknown as { name: string; results: object[] };
        expect(plotUnit.name).to.equal("plot_berkeleygw_band_structure");
        expect(plotUnit.results).to.deep.include({
            name: "file_content",
            basename: "band_structure.png",
            filetype: "image",
        });
    });
});
