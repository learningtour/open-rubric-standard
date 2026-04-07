import { describe, it, expect } from "vitest";
import { calculateScore, compareEvaluations } from "../src/engine/index.js";
import type { OrsRubric, EvaluationRecord } from "../src/engine/index.js";

function makeRubric(overrides: Record<string, unknown> = {}): OrsRubric {
  return {
    ors_version: "1.0",
    rubric: {
      id: "ors:rubric:test",
      name: "Test Rubric",
      scoring: {
        method: "weighted_average",
        scale: { min: 1, max: 5 },
        passing_score: 3.5,
        aggregation: "per_criterion",
      },
      criteria: [
        { id: "c1", name: "Quality", weight: 0.6, levels: [] },
        { id: "c2", name: "Speed", weight: 0.4, levels: [] },
      ],
      ...overrides,
    },
  };
}

describe("calculateScore — weighted_average", () => {
  it("calculates weighted average correctly", () => {
    const result = calculateScore(makeRubric(), [
      { criterion_id: "c1", score: 5 },
      { criterion_id: "c2", score: 3 },
    ]);
    // 5*0.6 + 3*0.4 = 3.0 + 1.2 = 4.2
    expect(result.total_score).toBe(4.2);
    expect(result.passed).toBe(true);
    expect(result.method).toBe("weighted_average");
  });

  it("marks as failed when below passing score", () => {
    const result = calculateScore(makeRubric(), [
      { criterion_id: "c1", score: 2 },
      { criterion_id: "c2", score: 2 },
    ]);
    // 2*0.6 + 2*0.4 = 2.0
    expect(result.total_score).toBe(2);
    expect(result.passed).toBe(false);
  });

  it("uses scale min for missing scores", () => {
    const result = calculateScore(makeRubric(), [
      { criterion_id: "c1", score: 5 },
      // c2 missing
    ]);
    // 5*0.6 + 1*0.4 = 3.4
    expect(result.total_score).toBe(3.4);
  });
});

describe("calculateScore — min_threshold", () => {
  it("returns the minimum score", () => {
    const rubric = makeRubric({
      scoring: {
        method: "min_threshold",
        scale: { min: 1, max: 5 },
        passing_score: 3.0,
      },
    });
    const result = calculateScore(rubric, [
      { criterion_id: "c1", score: 5 },
      { criterion_id: "c2", score: 2 },
    ]);
    expect(result.total_score).toBe(2);
    expect(result.passed).toBe(false);
  });
});

describe("calculateScore — max_deficit", () => {
  it("returns scale max minus largest deficit", () => {
    const rubric = makeRubric({
      scoring: {
        method: "max_deficit",
        scale: { min: 1, max: 5 },
        passing_score: 3.0,
      },
    });
    const result = calculateScore(rubric, [
      { criterion_id: "c1", score: 4 },
      { criterion_id: "c2", score: 2 },
    ]);
    // max deficit = 5 - 2 = 3, so total = 5 - 3 = 2
    expect(result.total_score).toBe(2);
    expect(result.passed).toBe(false);
  });
});

describe("calculateScore — per_criterion breakdown", () => {
  it("returns correct per-criterion data", () => {
    const result = calculateScore(makeRubric(), [
      { criterion_id: "c1", score: 4 },
      { criterion_id: "c2", score: 3 },
    ]);
    expect(result.per_criterion).toHaveLength(2);
    expect(result.per_criterion[0]).toEqual({
      criterion_id: "c1",
      criterion_name: "Quality",
      score: 4,
      weight: 0.6,
      weighted_score: 2.4,
    });
    expect(result.per_criterion[1].criterion_id).toBe("c2");
    expect(result.per_criterion[1].criterion_name).toBe("Speed");
    expect(result.per_criterion[1].score).toBe(3);
    expect(result.per_criterion[1].weight).toBe(0.4);
    expect(result.per_criterion[1].weighted_score).toBeCloseTo(1.2);
  });
});

describe("compareEvaluations", () => {
  it("detects improvement", () => {
    const eval1: EvaluationRecord = {
      ors_version: "1.0",
      evaluation: {
        id: "ors:eval:1",
        rubric_id: "ors:rubric:test",
        scores: [
          { criterion_id: "c1", score: 3 },
          { criterion_id: "c2", score: 2 },
        ],
        total_score: 2.6,
      },
    };
    const eval2: EvaluationRecord = {
      ors_version: "1.0",
      evaluation: {
        id: "ors:eval:2",
        rubric_id: "ors:rubric:test",
        scores: [
          { criterion_id: "c1", score: 4 },
          { criterion_id: "c2", score: 3 },
        ],
        total_score: 3.6,
      },
    };

    const comparison = compareEvaluations(eval1, eval2);
    expect(comparison.improved).toBe(true);
    expect(comparison.delta).toBe(1);
    expect(comparison.per_criterion).toEqual([
      { criterion_id: "c1", delta: 1 },
      { criterion_id: "c2", delta: 1 },
    ]);
  });

  it("detects regression", () => {
    const eval1: EvaluationRecord = {
      ors_version: "1.0",
      evaluation: {
        id: "ors:eval:1",
        rubric_id: "ors:rubric:test",
        scores: [{ criterion_id: "c1", score: 4 }],
        total_score: 4,
      },
    };
    const eval2: EvaluationRecord = {
      ors_version: "1.0",
      evaluation: {
        id: "ors:eval:2",
        rubric_id: "ors:rubric:test",
        scores: [{ criterion_id: "c1", score: 2 }],
        total_score: 2,
      },
    };

    const comparison = compareEvaluations(eval1, eval2);
    expect(comparison.improved).toBe(false);
    expect(comparison.delta).toBe(-2);
  });
});
