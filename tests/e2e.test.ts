import { describe, it, expect } from "vitest";
import { readFileSync } from "node:fs";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import {
  validateRubric,
  validateEvaluation,
  calculateScore,
  compareEvaluations,
} from "../src/index.js";
import { detectConvergence, detectConvergenceFromRubric } from "../src/engine/convergence.js";
import type { OrsRubric, EvaluationRecord } from "../src/engine/index.js";

const __dirname = dirname(fileURLToPath(import.meta.url));
const root = join(__dirname, "..");

function loadJson(path: string): unknown {
  return JSON.parse(readFileSync(join(root, path), "utf-8"));
}

describe("E2E: Full rubric lifecycle", () => {
  describe("Media production rubric → evaluate → score", () => {
    it("validates rubric, validates evaluation, calculates score", () => {
      // Step 1: Validate rubric
      const rubricData = loadJson("examples/media-production.ors.json");
      const rubricResult = validateRubric(rubricData);
      expect(rubricResult.valid).toBe(true);

      // Step 2: Validate evaluation
      const evalData = loadJson("examples/sample-evaluation.json");
      const evalResult = validateEvaluation(evalData);
      expect(evalResult.valid).toBe(true);

      // Step 3: Calculate score
      const rubric = rubricData as OrsRubric;
      const evaluation = evalData as EvaluationRecord;
      const scoreResult = calculateScore(rubric, evaluation.evaluation.scores);

      expect(scoreResult.total_score).toBeGreaterThan(0);
      expect(scoreResult.method).toBe("weighted_average");
      expect(scoreResult.per_criterion.length).toBe(4);
      expect(typeof scoreResult.passed).toBe("boolean");
    });
  });

  describe("All example rubrics validate successfully", () => {
    const rubricFiles = [
      "examples/media-production.ors.json",
      "examples/software-quality.ors.json",
      "examples/education-interview.ors.json",
      "examples/human-ai-collab.ors.json",
    ];

    for (const file of rubricFiles) {
      it(`validates ${file}`, () => {
        const data = loadJson(file);
        const result = validateRubric(data);
        expect(result.valid).toBe(true);
      });
    }
  });

  describe("SRAP demo: complete generate-evaluate-refine cycle", () => {
    const rubric = loadJson("demo/srap/rubric.ors.json") as OrsRubric;
    const iter1 = loadJson("demo/srap/iteration-1-eval.json") as EvaluationRecord;
    const iter2 = loadJson("demo/srap/iteration-2-eval.json") as EvaluationRecord;
    const iter3 = loadJson("demo/srap/iteration-3-eval.json") as EvaluationRecord;

    it("validates the SRAP demo rubric", () => {
      const result = validateRubric(rubric);
      expect(result.valid).toBe(true);
    });

    it("validates all iteration evaluations", () => {
      expect(validateEvaluation(iter1).valid).toBe(true);
      expect(validateEvaluation(iter2).valid).toBe(true);
      expect(validateEvaluation(iter3).valid).toBe(true);
    });

    it("iteration 1 fails (below passing score)", () => {
      const score = calculateScore(rubric, iter1.evaluation.scores);
      expect(score.passed).toBe(false);
      expect(score.total_score).toBeLessThan(3.5);
    });

    it("iteration 2 shows improvement but still fails", () => {
      const score = calculateScore(rubric, iter2.evaluation.scores);
      const comparison = compareEvaluations(iter1, iter2);

      expect(comparison.improved).toBe(true);
      expect(comparison.delta).toBeGreaterThan(0);
      expect(score.total_score).toBeGreaterThan(
        calculateScore(rubric, iter1.evaluation.scores).total_score
      );
    });

    it("iteration 3 passes the threshold", () => {
      const score = calculateScore(rubric, iter3.evaluation.scores);
      expect(score.passed).toBe(true);
      expect(score.total_score).toBeGreaterThanOrEqual(3.5);
    });

    it("detects convergence across all iterations", () => {
      const convergence = detectConvergence([iter1, iter2, iter3]);
      expect(convergence.evaluationCount).toBe(3);
      expect(convergence.deltas.length).toBe(2);
      // The last delta (iter2→iter3) should be smaller than the first (iter1→iter2)
      expect(Math.abs(convergence.deltas[1])).toBeLessThan(
        Math.abs(convergence.deltas[0])
      );
    });

    it("detects convergence using rubric config", () => {
      const result = detectConvergenceFromRubric(rubric, [iter1, iter2, iter3]);
      expect(result.threshold).toBe(0.1);
      expect(result.maxIterationsReached).toBe(false);
      // iter2→iter3 delta = 0.325, above 0.1, so not converged yet
      expect(result.evaluationCount).toBe(3);
    });

    it("evaluation chain is linked via previous_evaluation_id", () => {
      expect(iter1.evaluation.previous_evaluation_id).toBeNull();
      expect((iter2.evaluation as Record<string, unknown>).previous_evaluation_id).toBe("ors:eval:srap-demo-iter1");
      expect((iter3.evaluation as Record<string, unknown>).previous_evaluation_id).toBe("ors:eval:srap-demo-iter2");
    });

    it("iteration numbers increment correctly", () => {
      expect((iter1.evaluation as Record<string, unknown>).iteration).toBe(1);
      expect((iter2.evaluation as Record<string, unknown>).iteration).toBe(2);
      expect((iter3.evaluation as Record<string, unknown>).iteration).toBe(3);
    });
  });

  describe("Subject type agnosticism", () => {
    it("same rubric works for human, AI, and collaboration subjects", () => {
      const rubric = loadJson("examples/human-ai-collab.ors.json") as OrsRubric;
      const result = validateRubric(rubric);
      expect(result.valid).toBe(true);
      expect(rubric.rubric.subject_type).toBe("human-ai-collaboration");

      // Score with the rubric regardless of who the subject is
      const scores = rubric.rubric.criteria.map((c) => ({
        criterion_id: c.id,
        score: 4,
      }));

      const scoreResult = calculateScore(rubric, scores);
      expect(scoreResult.total_score).toBeGreaterThan(0);
      expect(scoreResult.passed).toBe(true);
    });
  });
});
