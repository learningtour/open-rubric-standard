import { describe, it, expect } from "vitest";
import {
  detectConvergence,
  detectConvergenceFromRubric,
} from "../src/engine/convergence.js";
import type { EvaluationRecord, OrsRubric } from "../src/engine/index.js";

function makeEval(
  id: string,
  totalScore: number,
  iteration?: number
): EvaluationRecord {
  return {
    ors_version: "1.0",
    evaluation: {
      id: `ors:eval:${id}`,
      rubric_id: "ors:rubric:test",
      scores: [{ criterion_id: "c1", score: totalScore }],
      total_score: totalScore,
      ...(iteration !== undefined ? { iteration } : {}),
    },
  };
}

describe("detectConvergence", () => {
  it("returns not converged for single evaluation", () => {
    const result = detectConvergence([makeEval("1", 3.0)]);
    expect(result.converged).toBe(false);
    expect(result.deltas).toEqual([]);
    expect(result.evaluationCount).toBe(1);
  });

  it("returns not converged for empty array", () => {
    const result = detectConvergence([]);
    expect(result.converged).toBe(false);
    expect(result.evaluationCount).toBe(0);
  });

  it("detects convergence when delta is below threshold", () => {
    const evals = [
      makeEval("1", 3.0, 1),
      makeEval("2", 3.5, 2),
      makeEval("3", 3.55, 3), // delta = 0.05, below default 0.1
    ];
    const result = detectConvergence(evals);
    expect(result.converged).toBe(true);
    expect(result.recentDelta).toBe(0.05);
    expect(result.trend).toBe("stalling");
  });

  it("does not converge when improvement is significant", () => {
    const evals = [
      makeEval("1", 2.0, 1),
      makeEval("2", 3.0, 2),
      makeEval("3", 3.8, 3), // delta = 0.8
    ];
    const result = detectConvergence(evals);
    expect(result.converged).toBe(false);
    expect(result.recentDelta).toBe(0.8);
    expect(result.trend).toBe("improving");
  });

  it("detects regression trend", () => {
    const evals = [
      makeEval("1", 4.0, 1),
      makeEval("2", 3.5, 2), // delta = -0.5
    ];
    const result = detectConvergence(evals);
    expect(result.converged).toBe(false);
    expect(result.recentDelta).toBe(-0.5);
    expect(result.trend).toBe("regressing");
  });

  it("respects custom threshold", () => {
    const evals = [
      makeEval("1", 3.0, 1),
      makeEval("2", 3.3, 2), // delta = 0.3
    ];
    // With threshold 0.5, this should converge
    const result = detectConvergence(evals, { threshold: 0.5 });
    expect(result.converged).toBe(true);
    expect(result.threshold).toBe(0.5);
  });

  it("respects window size for convergence", () => {
    const evals = [
      makeEval("1", 3.0, 1),
      makeEval("2", 3.5, 2), // delta = 0.5 (above threshold)
      makeEval("3", 3.55, 3), // delta = 0.05 (below threshold)
    ];
    // With windowSize 2, both last 2 deltas need to be below threshold
    const result = detectConvergence(evals, { windowSize: 2 });
    expect(result.converged).toBe(false);

    // With windowSize 1 (default), only the last delta matters
    const result2 = detectConvergence(evals, { windowSize: 1 });
    expect(result2.converged).toBe(true);
  });

  it("calculates all deltas correctly", () => {
    const evals = [
      makeEval("1", 1.0, 1),
      makeEval("2", 2.5, 2),
      makeEval("3", 3.0, 3),
      makeEval("4", 3.2, 4),
    ];
    const result = detectConvergence(evals);
    expect(result.deltas).toEqual([1.5, 0.5, 0.2]);
    expect(result.evaluationCount).toBe(4);
  });

  it("sorts evaluations by iteration number", () => {
    // Provide out of order
    const evals = [
      makeEval("3", 3.55, 3),
      makeEval("1", 3.0, 1),
      makeEval("2", 3.5, 2),
    ];
    const result = detectConvergence(evals);
    expect(result.deltas).toEqual([0.5, 0.05]);
    expect(result.recentDelta).toBe(0.05);
  });
});

describe("detectConvergenceFromRubric", () => {
  it("uses rubric iteration_config threshold", () => {
    const rubric: OrsRubric = {
      ors_version: "1.0",
      rubric: {
        id: "ors:rubric:test",
        name: "Test",
        scoring: {
          method: "weighted_average",
          scale: { min: 1, max: 5 },
          passing_score: 3.5,
        },
        criteria: [],
        iteration_config: {
          max_iterations: 5,
          convergence_threshold: 0.2,
        },
      },
    };

    const evals = [
      makeEval("1", 3.0, 1),
      makeEval("2", 3.15, 2), // delta = 0.15, below 0.2 threshold
    ];

    const result = detectConvergenceFromRubric(rubric, evals);
    expect(result.converged).toBe(true);
    expect(result.threshold).toBe(0.2);
    expect(result.maxIterationsReached).toBe(false);
  });

  it("detects max iterations reached", () => {
    const rubric: OrsRubric = {
      ors_version: "1.0",
      rubric: {
        id: "ors:rubric:test",
        name: "Test",
        scoring: {
          method: "weighted_average",
          scale: { min: 1, max: 5 },
        },
        criteria: [],
        iteration_config: {
          max_iterations: 3,
          convergence_threshold: 0.1,
        },
      },
    };

    const evals = [
      makeEval("1", 2.0, 1),
      makeEval("2", 3.0, 2),
      makeEval("3", 4.0, 3),
    ];

    const result = detectConvergenceFromRubric(rubric, evals);
    expect(result.maxIterationsReached).toBe(true);
    expect(result.converged).toBe(false); // Still improving
  });

  it("defaults to threshold 0.1 when no iteration_config", () => {
    const rubric: OrsRubric = {
      ors_version: "1.0",
      rubric: {
        id: "ors:rubric:test",
        name: "Test",
        scoring: {
          method: "weighted_average",
          scale: { min: 1, max: 5 },
        },
        criteria: [],
      },
    };

    const evals = [
      makeEval("1", 3.0, 1),
      makeEval("2", 3.05, 2),
    ];

    const result = detectConvergenceFromRubric(rubric, evals);
    expect(result.threshold).toBe(0.1);
    expect(result.converged).toBe(true);
    expect(result.maxIterationsReached).toBe(false);
  });
});
