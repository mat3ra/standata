import SUBWORKFLOWS from "./runtime_data/subworkflows.json";
import WORKFLOWS from "./runtime_data/workflows.json";
import workflowSubworkflowMapByApplication from "./runtime_data/workflows/workflowSubworkflowMapByApplication.json";
import {
    type StandataEntity,
    type WorkflowStandataRuntimeData,
    BaseWorkflowStandata,
} from "./workflowBase";

export { TAGS } from "./workflowBase";

export class WorkflowStandata extends BaseWorkflowStandata<StandataEntity> {
    static override runtimeData: WorkflowStandataRuntimeData = WORKFLOWS;

    getRelaxationWorkflowByApplication(appName: string) {
        return this.getRelaxationByApplication(appName);
    }
}

export class SubworkflowStandata extends BaseWorkflowStandata<StandataEntity> {
    static override runtimeData: WorkflowStandataRuntimeData = SUBWORKFLOWS;

    getRelaxationSubworkflowByApplication(appName: string) {
        return this.getRelaxationByApplication(appName);
    }
}

export { workflowSubworkflowMapByApplication };
