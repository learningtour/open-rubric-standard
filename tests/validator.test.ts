import { describe, it, expect } from "vitest";
import { validateRubric, validateRubricFile, validateEvaluation } from "../src/validator/index.js";
import { join } from "node:path";

const EXAMPLES_DIR = join(import.meta.dirname!, "..", "examples");

function minimalRubric(overrides: Record<string, unknown> = {}) {
  return {
    ors_version: "1.0",
    rubric: {
      id: "ors:rubric:test-001",
      name: "Test Rubric",
      description: "A test rubric",
      version: "1.0",
      created: "2026-04-06T10:00:00Z",
      modified: "2026-04-06T10:00:00Z",
      author: { name: "Test Author" },
      domain: "testing",
      subject_type: "any",
      scoring: {
        method: "weighted_average",
        scale: { min: 1, max: 5 },
      },
      criteria: [
        {
          id: "crit-001",
          name: "Test Criterion",
          description: "A test criterion",
          weight: 1.0,
          levels: [
            { value: 1, label: "Low", description: "Low performance" },
            { value: 5, label: "High", description: "High performance" },
          ],
        },
      ],
      ...overrides,
    },
  };
}

describe("validateRubric", () => {
  it("validates a minimal valid rubric", () => {
    const result = validateRubric(minimalRubric());
    expect(result.valid).toBe(true);
    expect(result.errors).toHaveLength(0);
  });

  it("rejects missing ors_version", () => {
    const result = validateRubric({ rubric: minimalRubric().rubric });
    expect(result.valid).toBe(false);
    expect(result.errors.some((e) => e.message.includes("ors_version"))).toBe(true);
  });

  it("rejects wrong ors_version", () => {
    const result = validateRubric({ ...minimalRubric(), ors_version: "2.0" });
    expect(result.valid).toBe(false);
  });

  it("rejects rubric without criteria", () => {
    const result = validateRubric(minimalRubric({ criteria: [] }));
    expect(result.valid).toBe(false);
  });

  it("rejects criterion with fewer than 2 levels", () => {
    const result = validateRubric(
      minimalRubric({
        criteria: [
          {
            id: "crit-001",
            name: "Test",
            description: "Test",
            weight: 1.0,
            levels: [{ value: 1, label: "Only", description: "Only one level" }],
          },
        ],
      })
    );
    expect(result.valid).toBe(false);
  });

  it("rejects invalid subject_type", () => {
    const result = validateRubric(minimalRubric({ subject_type: "robot" }));
    expect(result.valid).toBe(false);
  });

  it("accepts all valid subject_types", () => {
    for (const st of ["human", "ai", "human-ai-collaboration", "any"]) {
      const result = validateRubric(minimalRubric({ subject_type: st }));
      expect(result.valid).toBe(true);
    }
  });

  it("rejects invalid scoring method", () => {
    const result = validateRubric(
      minimalRubric({
        scoring: { method: "magic", scale: { min: 1, max: 5 } },
      })
    );
    expect(result.valid).toBe(false);
  });

  it("accepts all valid scoring methods", () => {
    for (const m of ["weighted_average", "min_threshold", "max_deficit", "custom"]) {
      const result = validateRubric(
        minimalRubric({
          scoring: { method: m, scale: { min: 1, max: 5 } },
        })
      );
      expect(result.valid).toBe(true);
    }
  });

  it("rejects invalid rubric id format", () => {
    const result = validateRubric(minimalRubric({ id: "bad-id" }));
    expect(result.valid).toBe(false);
  });

  it("rejects weight > 1", () => {
    const result = validateRubric(
      minimalRubric({
        criteria: [
          {
            id: "crit-001",
            name: "Test",
            description: "Test",
            weight: 1.5,
            levels: [
              { value: 1, label: "Low", description: "Low" },
              { value: 5, label: "High", description: "High" },
            ],
          },
        ],
      })
    );
    expect(result.valid).toBe(false);
  });

  it("rejects weight of 0", () => {
    const result = validateRubric(
      minimalRubric({
        criteria: [
          {
            id: "crit-001",
            name: "Test",
            description: "Test",
            weight: 0,
            levels: [
              { value: 1, label: "Low", description: "Low" },
              { value: 5, label: "High", description: "High" },
            ],
          },
        ],
      })
    );
    expect(result.valid).toBe(false);
  });

  it("validates rubric with all optional fields", () => {
    const result = validateRubric(
      minimalRubric({
        subject_types_supported: ["human", "ai", "human-ai-collaboration"],
        tags: ["test", "example"],
        language: "nl",
        license: "CC-BY-4.0",
        evaluation_config: {
          evaluator_type: "any",
          require_justification: true,
          confidence_threshold: 0.7,
          human_review_trigger: "score_below_passing",
        },
        iteration_config: {
          max_iterations: 5,
          convergence_threshold: 0.1,
          feedback_format: "structured",
          improvement_strategy: "lowest_score_first",
        },
        extends: null,
        composable_refs: [],
      })
    );
    expect(result.valid).toBe(true);
  });

  it("validates levels with ai_instruction and indicators", () => {
    const result = validateRubric(
      minimalRubric({
        criteria: [
          {
            id: "crit-001",
            name: "Test",
            description: "Test",
            weight: 1.0,
            levels: [
              {
                value: 1,
                label: "Low",
                description: "Low",
                indicators: ["No effort"],
                ai_instruction: "Output is poor",
              },
              {
                value: 5,
                label: "High",
                description: "High",
                indicators: ["Excellent work"],
                ai_instruction: "Output is excellent",
              },
            ],
          },
        ],
      })
    );
    expect(result.valid).toBe(true);
  });

  it("rejects additional properties on rubric", () => {
    const result = validateRubric(minimalRubric({ unknown_field: "value" }));
    expect(result.valid).toBe(false);
  });

  it("rejects non-object input", () => {
    expect(validateRubric("not an object").valid).toBe(false);
    expect(validateRubric(42).valid).toBe(false);
    expect(validateRubric(null).valid).toBe(false);
    expect(validateRubric([]).valid).toBe(false);
  });
});

describe("validateRubricFile — example rubrics", () => {
  const examples = [
    "media-production.ors.json",
    "software-quality.ors.json",
    "education-interview.ors.json",
    "human-ai-collab.ors.json",
  ];

  for (const file of examples) {
    it(`validates ${file}`, () => {
      const result = validateRubricFile(join(EXAMPLES_DIR, file));
      if (!result.valid) {
        console.error(`Errors in ${file}:`, result.errors);
      }
      expect(result.valid).toBe(true);
    });
  }
});

describe("validateEvaluation", () => {
  it("validates a minimal evaluation record", () => {
    const result = validateEvaluation({
      ors_version: "1.0",
      evaluation: {
        id: "ors:eval:test-001",
        rubric_id: "ors:rubric:test-001",
        subject: { type: "human" },
        evaluator: { type: "ai", model: "claude-opus-4-6" },
        timestamp: "2026-04-06T10:00:00Z",
        scores: [
          {
            criterion_id: "crit-001",
            score: 4,
            justification: "Good work",
          },
        ],
        total_score: 4.0,
        passed: true,
      },
    });
    expect(result.valid).toBe(true);
  });

  it("rejects evaluation without scores", () => {
    const result = validateEvaluation({
      ors_version: "1.0",
      evaluation: {
        id: "ors:eval:test-001",
        rubric_id: "ors:rubric:test-001",
        subject: { type: "human" },
        evaluator: { type: "ai" },
        timestamp: "2026-04-06T10:00:00Z",
        scores: [],
      },
    });
    expect(result.valid).toBe(false);
  });

  it("validates evaluation with feedback", () => {
    const result = validateEvaluation({
      ors_version: "1.0",
      evaluation: {
        id: "ors:eval:test-002",
        rubric_id: "ors:rubric:test-001",
        subject: { type: "ai" },
        evaluator: { type: "human", name: "Reviewer" },
        timestamp: "2026-04-06T11:00:00Z",
        iteration: 2,
        previous_evaluation_id: "ors:eval:test-001",
        scores: [{ criterion_id: "crit-001", score: 3 }],
        total_score: 3.0,
        passed: false,
        feedback: {
          strengths: ["Good structure"],
          improvements: ["Needs more depth"],
          priority_criteria: ["crit-001"],
          actionable_instructions: ["Add more detail to section 2"],
        },
      },
    });
    expect(result.valid).toBe(true);
  });
});
