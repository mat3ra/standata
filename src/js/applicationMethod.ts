import type { ApplicationSchema } from "@mat3ra/esse/dist/js/types";

import { MethodStandata } from "./method";
import MODEL_METHOD_DATA from "./runtime_data/applications/modelMethodMapByApplication.json";
import { ApplicationMethodParametersInterface } from "./types/applicationFilter";
import { ApplicationFilterStandata, FilterMode } from "./utils/applicationFilter";

export class ApplicationMethodStandata extends ApplicationFilterStandata {
    constructor() {
        const data = MODEL_METHOD_DATA;
        super(data?.methods as any, FilterMode.ALL_MATCH);
    }

    findByApplicationParameters({
        methodList,
        name,
        version,
        build,
        executable,
        flavor,
    }: ApplicationMethodParametersInterface): any[] {
        return this.filterByApplicationParameters(
            methodList,
            name,
            version,
            build,
            executable,
            flavor,
        );
    }

    getAvailableMethods(name: string): any {
        return this.getAvailableEntities(name);
    }

    /**
     * Version of the pseudopotentials this application version is tied to, as declared in
     * assets/applications/methods/<name>/<version>.yml, e.g. VASP 5.4.4 -> "5.4".
     * It is the same for every build of that version (GNU, Intel, ...). A version without a
     * methods file uses the closest lower version that has one, e.g. VASP 5.4.6 -> 5.4.4 -> "5.4".
     * Undefined when the application declares none (e.g. espresso), so any version may be used.
     */
    getPseudopotentialVersionForApplication({
        name,
        version,
    }: Pick<ApplicationSchema, "name"> & { version: string }): string | undefined {
        if (!version) {
            throw new Error(`Application version is required to find pseudopotentials: ${name}`);
        }
        const requirement = this.getFilterObjectsByApplicationVersion(name, version)
            .map((filterObject) => ("path" in filterObject ? filterObject.pseudopotential : null))
            .find(Boolean);

        return requirement?.version;
    }

    getDefaultMethodConfigForApplication(application: ApplicationSchema) {
        const { name, version, build /* executable, flavor */ } = application;

        const availableMethods = this.getAvailableMethods(name);
        if (!availableMethods || Object.keys(availableMethods).length === 0) {
            return { type: "unknown", subtype: "unknown" };
        }

        const methodStandata = new MethodStandata();
        const allMethods = methodStandata.getAll();

        return this.filterByApplicationParametersGetDefault(
            allMethods,
            name,
            version,
            build,
            // executable,
            // flavor,
        );
    }
}
