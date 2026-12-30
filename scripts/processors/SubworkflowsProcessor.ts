import * as path from "path";

import { BUILD_CONFIG } from "../../build-config";
import type { RuntimeData } from "../../src/js/types/standata";
import { TAGS } from "../../src/js/workflowBase";
import { BaseWorkflowSubworkflowProcessor } from "./BaseWorkflowSubworkflowProcessor";
import { EntityProcessor } from "./EntityProcessor";
import type { WorkflowEntityConfig } from "./types";
import createSubworkflow, { type SubworkflowData } from "./utils/createSubworkflow";

const defaultCategoryKeys = ["properties", "isMultimaterial", "tags", "application"] as const;

export class SubworkflowsProcessor extends BaseWorkflowSubworkflowProcessor<SubworkflowData> {
    constructor(rootDir: string) {
        super({
            rootDir,
            entityNamePlural: "subworkflows",
            assetsDir: BUILD_CONFIG.subworkflows.assets.path,
            dataDir: BUILD_CONFIG.subworkflows.data.path,
            buildDir: BUILD_CONFIG.subworkflows.build.path,
            excludedAssetFiles: [BUILD_CONFIG.subworkflows.assets.categories],
            categoriesRelativePath: BUILD_CONFIG.subworkflows.assets.categories,
            categoryKeys: defaultCategoryKeys,
        });
    }

    private get workflowSubworkflowMapByApplication() {
        return {
            workflows: {},
            subworkflows: this.entityMapByApplication,
        };
    }

    protected buildEntityConfigs() {
        const configs: WorkflowEntityConfig[] = [];
        const map = this.workflowSubworkflowMapByApplication;

        this.applications.forEach((appName) => {
            const subworkflows = map.subworkflows[appName];

            if (!subworkflows) {
                return;
            }

            Object.keys(subworkflows).forEach((subworkflowName) => {
                const subworkflowData = subworkflows[subworkflowName];
                const subworkflow = createSubworkflow(subworkflowData);
                const config = this.buildConfigFromEntityData(
                    subworkflowData,
                    subworkflowName,
                    appName,
                    subworkflow,
                );
                configs.push(config);
            });
        });

        return configs;
    }

    private get relaxationRuntimeDataPath(): string {
        return path.resolve(
            this.resolvedPaths.distRuntimeDir as string,
            BUILD_CONFIG.subworkflows.dist.relaxationSubworkflows,
        );
    }

    /**
     * Keeps `categories` complete: Standata ignores unknown tags, so with a missing application
     * category a search for that application would match the subworkflows of the others.
     */
    private static getRelaxationRuntimeData(runtimeData: RuntimeData): RuntimeData {
        const { categories, entities } = runtimeData.standataConfig;
        const relaxationEntities = entities.filter((entity) => {
            return entity.categories.includes(TAGS.RELAXATION);
        });

        return {
            standataConfig: { categories, entities: relaxationEntities },
            filesMapByName: Object.fromEntries(
                relaxationEntities.map(({ filename }) => [
                    filename,
                    runtimeData.filesMapByName[filename],
                ]),
            ),
        };
    }

    protected additionalProcessing(): void {
        EntityProcessor.createJsRuntimeFile(
            SubworkflowsProcessor.getRelaxationRuntimeData(this.generateRuntimeDataConfig()),
            this.relaxationRuntimeDataPath,
            this.options.areKeysSorted,
            this.options.excludeKeys,
        );
    }
}
