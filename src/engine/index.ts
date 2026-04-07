export interface OrsRubric {
  ors_version: string;
  rubric: {
    id: string;
    name: string;
    scoring: ScoringConfig;
    criteria: Criterion[];
    [key: string]: unknown;
  };
}

export interface ScoringConfig {
  method: "weighted_average" | "min_threshold" | "max_deficit" | "custom";
  scale: { min: number; max: number; step?: number };
  passing_score?: number;
  aggregation?: "per_criterion" | "holistic";
  custom_formula?: string;
}

export interface Criterion {
  id: string;
  name: string;
  weight: number;
  levels: Level[];
  [key: string]: unknown;
}

export interface Level {
  value: number;
  label: string;
  description: string;
  [key: string]: unknown;
}

export interface CriterionScore {
  criterion_id: string;
  score: number;
  justification?: string;
  [key: string]: unknown;
}

export interface EvaluationRecord {
  ors_version: string;
  evaluation: {
    id: string;
    rubric_id: string;
    scores: CriterionScore[];
    total_score?: number;
    passed?: boolean;
    [key: string]: unknown;
  };
}

export interface ScoreResult {
  total_score: number;
  passed: boolean;
  per_criterion: {
    criterion_id: string;
    criterion_name: string;
    score: number;
    weight: number;
    weighted_score: number;
  }[];
  method: string;
}

export function calculateScore(
  rubric: OrsRubric,
  scores: CriterionScore[]
): ScoreResult {
  const { scoring, criteria } = rubric.rubric;
  const scoreMap = new Map(scores.map((s) => [s.criterion_id, s.score]));

  const perCriterion = criteria.map((c) => {
    const score = scoreMap.get(c.id) ?? scoring.scale.min;
    return {
      criterion_id: c.id,
      criterion_name: c.name,
      score,
      weight: c.weight,
      weighted_score: score * c.weight,
    };
  });

  let total_score: number;

  switch (scoring.method) {
    case "weighted_average":
      total_score = perCriterion.reduce((sum, c) => sum + c.weighted_score, 0);
      break;

    case "min_threshold":
      total_score = Math.min(...perCriterion.map((c) => c.score));
      break;

    case "max_deficit": {
      const maxDeficit = Math.max(
        ...perCriterion.map((c) => scoring.scale.max - c.score)
      );
      total_score = scoring.scale.max - maxDeficit;
      break;
    }

    case "custom":
      total_score = perCriterion.reduce((sum, c) => sum + c.weighted_score, 0);
      break;

    default:
      total_score = perCriterion.reduce((sum, c) => sum + c.weighted_score, 0);
  }

  const passed =
    scoring.passing_score !== undefined
      ? total_score >= scoring.passing_score
      : true;

  return {
    total_score: Math.round(total_score * 1000) / 1000,
    passed,
    per_criterion: perCriterion,
    method: scoring.method,
  };
}

export function compareEvaluations(
  eval1: EvaluationRecord,
  eval2: EvaluationRecord
): {
  improved: boolean;
  delta: number;
  per_criterion: { criterion_id: string; delta: number }[];
} {
  const scores1 = new Map(
    eval1.evaluation.scores.map((s) => [s.criterion_id, s.score])
  );
  const scores2 = new Map(
    eval2.evaluation.scores.map((s) => [s.criterion_id, s.score])
  );

  const per_criterion: { criterion_id: string; delta: number }[] = [];
  for (const [id, score2] of scores2) {
    const score1 = scores1.get(id) ?? 0;
    per_criterion.push({ criterion_id: id, delta: score2 - score1 });
  }

  const total1 = eval1.evaluation.total_score ?? 0;
  const total2 = eval2.evaluation.total_score ?? 0;
  const delta = Math.round((total2 - total1) * 1000) / 1000;

  return {
    improved: delta > 0,
    delta,
    per_criterion,
  };
}
