import ApplicationRegistry from "./ApplicationRegistry";
import methodTree from "./ui/methodTree.json";
import modelTree from "./ui/modelTree.json";
import baseUiSchema from "./ui/schemas.json";

export { Standata } from "./base";
export { MaterialStandata } from "./material";
// The following are intentionally NOT re-exported, since they statically import large data that must
// stay out of browser bundles. Import them from their own modules, in server code only:
// - MetaPropertyStandata, PseudopotentialStandata: "@mat3ra/standata/dist/js/metaProperty"
// - WorkflowStandata, SubworkflowStandata, workflowSubworkflowMapByApplication:
//   "@mat3ra/standata/dist/js/workflow" (use RelaxationSubworkflowStandata in the browser)
export type {
    MetaPropertyMethodName,
    MetaPropertySeedEntry,
    PseudopotentialFilter,
} from "./metaProperty";
export { PropertyStandata } from "./property";
export { RelaxationSubworkflowStandata } from "./relaxationSubworkflow";
export { ApplicationModelStandata } from "./applicationModel";
export { ApplicationMethodStandata } from "./applicationMethod";
export { ModelStandata } from "./model";
export { MethodStandata } from "./method";
export { ModelMethodFilter, filterMethodsByModel } from "./modelMethodFilter";
export { applicationVersionSatisfiesSupportedRange } from "./utils/applicationVersion";
export { setupNunjucksEnvironment } from "./utils/template";
export { setUnitLinks } from "./utils/unit";

export { modelTree, methodTree, baseUiSchema, ApplicationRegistry };
