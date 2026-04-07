import { describe, it, expect } from "vitest";
import {
  resolveExtends,
  composeRubrics,
  normalizeWeights,
} from "../src/engine/compose.js";
import type { OrsRubric, Criterion } from "../src/engine/index.js";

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
      },
      criteria: [
        {
          id: "c1",
          name: "Quality",
          weight: 0.6,
          levels: [
            { value: 1, label: "Low", description: "Low quality" },
            { value: 5, label: "High", description: "High quality" },
          ],
        },
        {
          id: "c2",
          name: "Speed",
          weight: 0.4,
          levels: [
            { value: 1, label: "Slow", description: "Slow work" },
            { value: 5, label: "Fast", description: "Fast work" },
          ],
        },
      ],
      ...overrides,
    },
  };
}

describe("normalizeWeights", () => {
  it("normalizes weights to sum to 1", () => {
    const criteria: Criterion[] = [
      { id: "a", name: "A", weight: 3, levels: [] },
      { id: "b", name: "B", weight: 7, levels: [] },
    ];
    const normalized = normalizeWeights(criteria);
    const sum = normalized.reduce((acc, c) => acc + c.weight, 0);
    expect(sum).toBeCloseTo(1, 4);
    expect(normalized[0].weight).toBeCloseTo(0.3, 4);
    expect(normalized[1].weight).toBeCloseTo(0.7, 4);
  });

  it("returns empty array for empty input", () => {
    expect(normalizeWeights([])).toEqual([]);
  });

  it("handles already normalized weights", () => {
    const criteria: Criterion[] = [
      { id: "a", name: "A", weight: 0.5, levels: [] },
      { id: "b", name: "B", weight: 0.5, levels: [] },
    ];
    const normalized = normalizeWeights(criteria);
    expect(normalized[0].weight).toBe(0.5);
    expect(normalized[1].weight).toBe(0.5);
  });
});

describe("resolveExtends", () => {
  it("child criteria override parent criteria with the same id", () => {
    const parent = makeRubric({
      id: "ors:rubric:parent",
      name: "Parent",
      criteria: [
        {
          id: "c1",
          name: "Parent Quality",
          weight: 0.5,
          levels: [
            { value: 1, label: "Low", description: "Low" },
            { value: 5, label: "High", description: "High" },
          ],
        },
        {
          id: "c2",
          name: "Parent Speed",
          weight: 0.5,
          levels: [
            { value: 1, label: "Slow", description: "Slow" },
            { value: 5, label: "Fast", description: "Fast" },
          ],
        },
      ],
    });

    const child = makeRubric({
      id: "ors:rubric:child",
      name: "Child",
      criteria: [
        {
          id: "c1",
          name: "Child Quality",
          weight: 0.7,
          levels: [
            { value: 1, label: "Bad", description: "Bad" },
            { value: 5, label: "Great", description: "Great" },
          ],
        },
      ],
    });

    const merged = resolveExtends(child, parent);
    expect(merged.rubric.name).toBe("Child");
    expect(merged.rubric.criteria).toHaveLength(2);

    const c1 = merged.rubric.criteria.find((c) => c.id === "c1");
    expect(c1?.name).toBe("Child Quality");

    const c2 = merged.rubric.criteria.find((c) => c.id === "c2");
    expect(c2?.name).toBe("Parent Speed");
  });

  it("inherits parent-only criteria", () => {
    const parent = makeRubric({
      id: "ors:rubric:parent",
      criteria: [
        { id: "p1", name: "Parent Only", weight: 0.5, levels: [] },
        { id: "shared", name: "Shared", weight: 0.5, levels: [] },
      ],
    });

    const child = makeRubric({
      id: "ors:rubric:child",
      criteria: [
        { id: "shared", name: "Child Shared", weight: 0.5, levels: [] },
        { id: "c1", name: "Child Only", weight: 0.5, levels: [] },
      ],
    });

    const merged = resolveExtends(child, parent);
    expect(merged.rubric.criteria).toHaveLength(3);
    const ids = merged.rubric.criteria.map((c) => c.id);
    expect(ids).toContain("p1");
    expect(ids).toContain("shared");
    expect(ids).toContain("c1");
  });

  it("renormalizes weights after merge", () => {
    const parent = makeRubric({
      criteria: [
        { id: "c1", name: "A", weight: 0.5, levels: [] },
      ],
    });
    const child = makeRubric({
      criteria: [
        { id: "c2", name: "B", weight: 0.5, levels: [] },
      ],
    });

    const merged = resolveExtends(child, parent);
    const sum = merged.rubric.criteria.reduce((acc, c) => acc + c.weight, 0);
    expect(sum).toBeCloseTo(1, 4);
  });

  it("child scoring overrides parent scoring", () => {
    const parent = makeRubric({
      scoring: {
        method: "weighted_average",
        scale: { min: 0, max: 10 },
        passing_score: 5,
      },
    });
    const child = makeRubric({
      scoring: {
        method: "min_threshold",
        scale: { min: 1, max: 5 },
        passing_score: 3,
      },
    });

    const merged = resolveExtends(child, parent);
    expect(merged.rubric.scoring.method).toBe("min_threshold");
    expect(merged.rubric.scoring.scale.max).toBe(5);
    expect(merged.rubric.scoring.passing_score).toBe(3);
  });
});

describe("composeRubrics", () => {
  it("combines criteria from multiple rubrics", () => {
    const base = makeRubric({
      criteria: [
        { id: "c1", name: "Quality", weight: 0.5, levels: [] },
      ],
    });
    const ref1 = makeRubric({
      criteria: [
        { id: "c2", name: "Speed", weight: 0.3, levels: [] },
      ],
    });
    const ref2 = makeRubric({
      criteria: [
        { id: "c3", name: "Style", weight: 0.2, levels: [] },
      ],
    });

    const composed = composeRubrics(base, [ref1, ref2]);
    expect(composed.rubric.criteria).toHaveLength(3);
    const ids = composed.rubric.criteria.map((c) => c.id);
    expect(ids).toContain("c1");
    expect(ids).toContain("c2");
    expect(ids).toContain("c3");
  });

  it("deduplicates criteria by id (base takes precedence)", () => {
    const base = makeRubric({
      criteria: [
        { id: "c1", name: "Base Quality", weight: 0.6, levels: [] },
      ],
    });
    const ref = makeRubric({
      criteria: [
        { id: "c1", name: "Ref Quality", weight: 0.4, levels: [] },
        { id: "c2", name: "Extra", weight: 0.3, levels: [] },
      ],
    });

    const composed = composeRubrics(base, [ref]);
    expect(composed.rubric.criteria).toHaveLength(2);
    const c1 = composed.rubric.criteria.find((c) => c.id === "c1");
    expect(c1?.name).toBe("Base Quality");
  });

  it("renormalizes weights to sum to 1", () => {
    const base = makeRubric({
      criteria: [
        { id: "c1", name: "A", weight: 0.5, levels: [] },
      ],
    });
    const ref = makeRubric({
      criteria: [
        { id: "c2", name: "B", weight: 0.5, levels: [] },
        { id: "c3", name: "C", weight: 0.5, levels: [] },
      ],
    });

    const composed = composeRubrics(base, [ref]);
    const sum = composed.rubric.criteria.reduce((acc, c) => acc + c.weight, 0);
    expect(sum).toBeCloseTo(1, 3);
  });

  it("preserves base rubric identity", () => {
    const base = makeRubric({
      id: "ors:rubric:base",
      name: "Base Rubric",
    });
    const ref = makeRubric({
      id: "ors:rubric:ref",
      name: "Ref Rubric",
    });

    const composed = composeRubrics(base, [ref]);
    expect(composed.rubric.id).toBe("ors:rubric:base");
    expect(composed.rubric.name).toBe("Base Rubric");
  });
});
