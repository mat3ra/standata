import { expect } from "chai";
import * as fs from "fs";
import * as yaml from "js-yaml";
import { Environment, FileSystemLoader } from "nunjucks";
import * as path from "path";

import { setupNunjucksEnvironment } from "../../src/js/utils/template";

type Q3Input = {
    method: {
        pseudopotentials: Record<string, string>;
    };
};

type Q3NonSelfConsistentInput = {
    control: {
        calculation: string;
        prefix: string;
        kpoints_list: [number, number, number, number][];
    };
};

type Q3BandStructureInput = {
    control: {
        calculation: string;
        prefix: string;
        outdir: string;
        band_path: { label: string; coordinates: [number, number, number] }[];
        band_path_points_per_segment: number[];
        kpoints_list: [number, number, number, number][];
    };
};

describe("Q3 Template Rendering", () => {
    const templateDirectory = path.join(
        __dirname,
        "../../assets/applications/input_files_templates/q3",
    );
    const environment = setupNunjucksEnvironment(
        new Environment(new FileSystemLoader(templateDirectory)),
    );

    it("renders selected pseudopotential paths for every atomic species", () => {
        const templateName = "scf.j2.yml";
        const template = environment.getTemplate(templateName);
        const ironPseudopotentialPath =
            "/export/share/pseudo/fe/gga/pbe/gbrv/1.0/us/fe_pbe_gbrv_1.0.upf";
        const oxygenPseudopotentialPath =
            "/export/share/pseudo/o/gga/pbe/gbrv/1.2/us/o_pbe_gbrv_1.2.upf";
        const renderedInput = template.render({
            input: {
                ATOMIC_SPECIES: [
                    { X: "Fe", Mass_X: 55.845, PseudoPot_X: ironPseudopotentialPath },
                    { X: "O", Mass_X: 15.999, PseudoPot_X: oxygenPseudopotentialPath },
                ],
            },
            cutoffs: { wavefunction: 30, density: 240 },
            kgrid: { dimensions: [3, 3, 3], shifts: [0, 0, 0] },
        });
        const input = yaml.load(renderedInput) as Q3Input;

        expect(input.method.pseudopotentials).to.deep.equal({
            Fe: ironPseudopotentialPath,
            O: oxygenPseudopotentialPath,
        });
    });

    it("renders the job's material into material.json at workflow render time", () => {
        const materialDocument = {
            name: "Si",
            lattice: { a: 3.867, b: 3.867, c: 3.867, alpha: 60, beta: 60, gamma: 60, type: "FCC" },
            basis: {
                units: "crystal",
                elements: [
                    { id: 0, value: "Si" },
                    { id: 1, value: "Si" },
                ],
                coordinates: [
                    { id: 0, value: [0, 0, 0] },
                    { id: 1, value: [0.25, 0.25, 0.25] },
                ],
            },
        };
        // Job.render passes a made Material instance; dump serializes it through toJSON.
        const material = { toJSON: () => materialDocument };

        const renderedInput = environment.getTemplate("material.json.j2").render({ material });

        expect(JSON.parse(renderedInput)).to.deep.equal(materialDocument);
    });

    it("renders the full Monkhorst-Pack grid as the NSCF k-point list", () => {
        const template = environment.getTemplate("nscf.j2.yml");
        const renderedInput = template.render({
            input: {
                ATOMIC_SPECIES: [{ X: "Cu", Mass_X: 63.546, PseudoPot_X: "/pseudo/cu.upf" }],
            },
            cutoffs: { wavefunction: 40, density: 320 },
            kgrid: { dimensions: [4, 3, 2], shifts: [0, 1, 0] },
        });
        const input = yaml.load(renderedInput) as Q3NonSelfConsistentInput;
        const kpointsList = input.control.kpoints_list;
        const weightSum = kpointsList.reduce((sum, kpoint) => sum + kpoint[3], 0);
        const coordinates = kpointsList.flatMap((kpoint) => kpoint.slice(0, 3));

        expect(input.control.calculation).to.equal("nscf");
        expect(input.control.prefix).to.equal("q3");
        expect(kpointsList).to.have.lengthOf(4 * 3 * 2);
        expect(weightSum).to.be.closeTo(2.0, 1.0e-9);
        expect(coordinates.every((value) => value >= -0.5 && value < 0.5)).to.equal(true);
        // Unshifted 4-point axis folds 0.5 to -0.5; shifted 3-point axis starts at 1/6
        const [foldedX, shiftedY, unshiftedZ] = kpointsList[2 * 3 * 2];
        expect(foldedX).to.equal(-0.5);
        expect(shiftedY).to.be.closeTo(1 / 6, 1.0e-9);
        expect(unshiftedZ).to.equal(0);
    });

    describe("band structure", () => {
        // Γ-X-L with 4 points on Γ-X and 2 on X-L, as KPathFormDataManager renders it.
        const kpath = [
            { point: "Γ", steps: 4, coordinates: [0, 0, 0] },
            { point: "X", steps: 2, coordinates: [0.5, 0, 0.5] },
            { point: "L", steps: 10, coordinates: [0.5, 0.5, 0.5] },
        ];
        const renderBandStructureInput = () =>
            yaml.load(
                environment.getTemplate("bands.j2.yml").render({
                    input: {
                        ATOMIC_SPECIES: [
                            { X: "Si", Mass_X: 28.0855, PseudoPot_X: "/pseudo/si.upf" },
                        ],
                    },
                    cutoffs: { wavefunction: 40, density: 320 },
                    kpath,
                }),
            ) as Q3BandStructureInput;

        it("runs a non-self-consistent pass on the SCF run's prefix and outdir", () => {
            const { control } = renderBandStructureInput();
            expect(control.calculation).to.equal("nscf");
            expect(control.prefix).to.equal("q3");
            expect(control.outdir).to.equal("./outdir/");
        });

        it("states the path with one point count per segment", () => {
            const { control } = renderBandStructureInput();
            expect(control.band_path.map((vertex) => vertex.label)).to.deep.equal(["Γ", "X", "L"]);
            expect(control.band_path[1].coordinates).to.deep.equal([0.5, 0, 0.5]);
            // The last vertex's steps start no segment.
            expect(control.band_path_points_per_segment).to.deep.equal([4, 2]);
        });

        it("lays the path out as the k-point list, each segment without its end vertex", () => {
            const { kpoints_list: kpointsList } = renderBandStructureInput().control;
            const coordinates = kpointsList.map((kpoint) => kpoint.slice(0, 3));
            expect(kpointsList).to.have.lengthOf(4 + 2 + 1);
            expect(coordinates[0]).to.deep.equal([0, 0, 0]);
            expect(coordinates[1]).to.deep.equal([0.125, 0, 0.125]);
            expect(coordinates[4]).to.deep.equal([0.5, 0, 0.5]);
            expect(coordinates[5]).to.deep.equal([0.5, 0.25, 0.5]);
            expect(coordinates[6]).to.deep.equal([0.5, 0.5, 0.5]);
            expect(kpointsList.every((kpoint) => kpoint[3] === 1)).to.equal(true);
        });
    });

    it("renders the DOS Python script verbatim", () => {
        const templateName = "extract_dos.py";
        const rawScript = fs.readFileSync(path.join(templateDirectory, templateName), "utf8");
        const renderedScript = environment.getTemplate(templateName).render({});

        expect(renderedScript.trim()).to.equal(rawScript.trim());
        expect(renderedScript).to.include(
            "from q3.workflows.dos import add_density_of_states_to_results",
        );
        expect(renderedScript).to.include('OUTDIR = Path("outdir")');
        expect(renderedScript).to.include('PREFIX = "q3"');
    });

    it("adds the DOS to the results file of the NSCF run it reads", () => {
        const nonSelfConsistentInput = fs.readFileSync(
            path.join(templateDirectory, "nscf.j2.yml"),
            "utf8",
        );
        expect(nonSelfConsistentInput).to.include("prefix: q3\n");
        expect(nonSelfConsistentInput).to.include("outdir: ./outdir/\n");
    });

    describe("shell scripts", () => {
        const shellTemplateDirectory = path.join(
            __dirname,
            "../../assets/applications/input_files_templates/shell",
        );
        const shellEnvironment = setupNunjucksEnvironment(
            new Environment(new FileSystemLoader(shellTemplateDirectory)),
        );
        const renderScript = (templateName: string) => {
            const rawScript = fs.readFileSync(
                path.join(shellTemplateDirectory, templateName),
                "utf8",
            );
            const renderedScript = shellEnvironment.getTemplate(templateName).render({});
            return { rawScript, renderedScript };
        };

        it("renders the DOS shell script verbatim", () => {
            const { rawScript, renderedScript } = renderScript("bash_q3_dos.j2.sh");
            expect(renderedScript.trim()).to.equal(rawScript.trim());
            expect(renderedScript).to.include("module load q3");
            expect(renderedScript).to.include("$EXEC_CMD python extract_dos.py");
        });
    });
});
