import type { EvaluationRecord, OrsRubric } from "./index.js";

export interface ConvergenceResult {
  /** Whether the series has converged (improvement below threshold) */
  converged: boolean;
  /** The most recent delta between the last two evaluations */
  recentDelta: number;
  /** Threshold used for convergence detection */
  threshold: number;
  /** Number of evaluations analyzed */
  evaluationCount: number;
  /** All deltas between consecutive evaluations */
  deltas: number[];
  /** Trend: "improving", "stalling", "regressing" */
  trend: "improving" | "stalling" | "regressing";
}

export interface ConvergenceOptions {
  /** Override convergence threshold (default: 0.1) */
  threshold?: number;
  /** Number of consecutive stalling iterations to trigger convergence (default: 1) */
  windowSize?: number;
}

/**
 * Detect convergence across a series of evaluations.
 *
 * Convergence means: improvement between consecutive evaluations
 * has dropped below the convergence_threshold, signalling that
 * further iterations are unlikely to yield meaningful improvement.
 */
export function detectConvergence(
  evaluations: EvaluationRecord[],
  options?: ConvergenceOptions
): ConvergenceResult {
  const threshold = options?.threshold ?? 0.1;
  const windowSize = options?.windowSize ?? 1;

  if (evaluations.length < 2) {
    return {
      converged: false,
      recentDelta: 0,
      threshold,
      evaluationCount: evaluations.length,
      deltas: [],
      trend: "improving",
    };
  }

  // Sort by iteration number if available, otherwise assume order
  const sorted = [...evaluations].sort((a, b) => {
    const iterA =
      (a.evaluation as Record<string, unknown>).iteration as number | undefined;
    const iterB =
      (b.evaluation as Record<string, unknown>).iteration as number | undefined;
    return (iterA ?? 0) - (iterB ?? 0);
  });

  // Calculate deltas between consecutive evaluations
  const deltas: number[] = [];
  for (let i = 1; i < sorted.length; i++) {
    const prev = sorted[i - 1].evaluation.total_score ?? 0;
    const curr = sorted[i].evaluation.total_score ?? 0;
    deltas.push(Math.round((curr - prev) * 1000) / 1000);
  }

  const recentDelta = deltas[deltas.length - 1];

  // Check if the last `windowSize` deltas are all below threshold
  const recentDeltas = deltas.slice(-windowSize);
  const converged =
    recentDeltas.length >= windowSize &&
    recentDeltas.every((d) => Math.abs(d) < threshold);

  // Determine trend from recent deltas
  const avgRecentDelta =
    recentDeltas.reduce((sum, d) => sum + d, 0) / recentDeltas.length;
  const trend: "improving" | "stalling" | "regressing" =
    avgRecentDelta >= threshold
      ? "improving"
      : avgRecentDelta <= -threshold
        ? "regressing"
        : "stalling";

  return {
    converged,
    recentDelta,
    threshold,
    evaluationCount: evaluations.length,
    deltas,
    trend,
  };
}

/**
 * Detect convergence using rubric's iteration_config settings.
 * Reads convergence_threshold and max_iterations from the rubric.
 */
export function detectConvergenceFromRubric(
  rubric: OrsRubric,
  evaluations: EvaluationRecord[]
): ConvergenceResult & { maxIterationsReached: boolean } {
  const iterConfig = (
    rubric.rubric as Record<string, unknown>
  ).iteration_config as
    | {
        max_iterations?: number;
        convergence_threshold?: number;
      }
    | undefined;

  const threshold = iterConfig?.convergence_threshold ?? 0.1;
  const maxIterations = iterConfig?.max_iterations ?? Infinity;

  const result = detectConvergence(evaluations, { threshold });

  return {
    ...result,
    maxIterationsReached: evaluations.length >= maxIterations,
  };
}
