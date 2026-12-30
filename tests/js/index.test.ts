import { expect } from "chai";
import { execFileSync } from "child_process";
import path from "path";

/** Data that must not reach browser bundles, as paths relative to `runtime_data`. */
const SERVER_ONLY_DATA = [
    "workflows.json",
    "subworkflows.json",
    "workflows/workflowSubworkflowMapByApplication.json",
    "metaProperties/",
];

/**
 * Loads the module in a new process, because the other tests fill the module cache of this one.
 * Paths are relative to the repository root, where mocha runs.
 */
function getRuntimeDataLoadedBy(modulePath: string): string[] {
    const script = `
        require(${JSON.stringify(modulePath)});
        console.log(JSON.stringify(Object.keys(require.cache)));
    `;
    const output = execFileSync(
        process.execPath,
        ["--require", "./tests/js/ts-node-register.js", "--eval", script],
        { encoding: "utf8" },
    );
    const loadedFiles: string[] = JSON.parse(output);

    return loadedFiles
        .map((file) => file.split(path.sep).join("/").split("/runtime_data/")[1])
        .filter(Boolean);
}

function getServerOnlyData(files: string[]): string[] {
    return files.filter((file) => SERVER_ONLY_DATA.some((prefix) => file.startsWith(prefix)));
}

describe("Package root", () => {
    it("does not load the server-only data", function test() {
        this.timeout(20000);
        const files = getRuntimeDataLoadedBy("./src/js");

        expect(files).to.include("relaxationSubworkflows.json");
        expect(getServerOnlyData(files)).to.deep.equal([]);
    });

    it("leaves the full workflow data available from its own module", function test() {
        this.timeout(20000);
        const files = getRuntimeDataLoadedBy("./src/js/workflow");

        expect(getServerOnlyData(files)).to.have.members([
            "workflows.json",
            "subworkflows.json",
            "workflows/workflowSubworkflowMapByApplication.json",
        ]);
    });
});
