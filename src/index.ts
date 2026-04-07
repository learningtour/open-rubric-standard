export {
  validateRubric,
  validateEvaluation,
  validateRubricFile,
  validateEvaluationFile,
} from "./validator/index.js";
export type { ValidationResult, ValidationError } from "./validator/index.js";

export {
  calculateScore,
  compareEvaluations,
} from "./engine/index.js";
export type {
  OrsRubric,
  ScoringConfig,
  Criterion,
  Level,
  CriterionScore,
  EvaluationRecord,
  ScoreResult,
} from "./engine/index.js";

export {
  detectConvergence,
  detectConvergenceFromRubric,
} from "./engine/convergence.js";
export type {
  ConvergenceResult,
  ConvergenceOptions,
} from "./engine/convergence.js";

export {
  resolveExtends,
  composeRubrics,
  normalizeWeights,
} from "./engine/compose.js";

export {
  rubricToMarkdown,
  rubricToCanvasCsv,
  convertRubric,
} from "./converters/index.js";
