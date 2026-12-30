import RELAXATION_SUBWORKFLOWS from "./runtime_data/relaxationSubworkflows.json";
import {
    type StandataEntity,
    type WorkflowStandataRuntimeData,
    BaseWorkflowStandata,
} from "./workflowBase";

/**
 * Only the relaxation subworkflows, so that browser code can look them up without loading the
 * data for all subworkflows. The full set is available in `SubworkflowStandata`.
 */
export class RelaxationSubworkflowStandata extends BaseWorkflowStandata<StandataEntity> {
    static override runtimeData: WorkflowStandataRuntimeData = RELAXATION_SUBWORKFLOWS;

    getRelaxationSubworkflowByApplication(appName: string) {
        return this.getRelaxationByApplication(appName);
    }
}
