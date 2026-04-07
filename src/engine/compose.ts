import type { OrsRubric, Criterion } from "./index.js";

/**
 * Normalize weights so they sum to 1.
 */
export function normalizeWeights(criteria: Criterion[]): Criterion[] {
  if (criteria.length === 0) return [];
  const sum = criteria.reduce((acc, c) => acc + c.weight, 0);
  if (sum === 0) return criteria;
  return criteria.map((c) => ({
    ...c,
    weight: Math.round((c.weight / sum) * 10000) / 10000,
  }));
}

/**
 * Merge a parent rubric into a child rubric. Child fields override parent fields.
 * Criteria are merged by id — child criteria override parent criteria with the same id,
 * and parent-only criteria are inherited.
 */
export function resolveExtends(
  child: OrsRubric,
  parent: OrsRubric
): OrsRubric {
  const childCriteriaMap = new Map(
    child.rubric.criteria.map((c) => [c.id, c])
  );
  const parentCriteriaMap = new Map(
    parent.rubric.criteria.map((c) => [c.id, c])
  );

  // Start with parent criteria, then override/add child criteria
  const mergedMap = new Map<string, Criterion>();
  for (const [id, criterion] of parentCriteriaMap) {
    mergedMap.set(id, criterion);
  }
  for (const [id, criterion] of childCriteriaMap) {
    mergedMap.set(id, criterion);
  }

  const mergedCriteria = normalizeWeights([...mergedMap.values()]);

  // Merge rubric fields: parent provides defaults, child overrides
  const parentRubric = parent.rubric;
  const childRubric = child.rubric;

  const mergedMetadata = {
    ...(parentRubric.metadata as Record<string, unknown> | undefined),
    ...(childRubric.metadata as Record<string, unknown> | undefined),
  };

  const merged: OrsRubric = {
    ors_version: child.ors_version,
    rubric: {
      ...parentRubric,
      ...childRubric,
      criteria: mergedCriteria,
      scoring: {
        ...parentRubric.scoring,
        ...childRubric.scoring,
      },
    },
  };

  // Merge optional config objects if present
  if (parentRubric.evaluation_config || childRubric.evaluation_config) {
    (merged.rubric as Record<string, unknown>).evaluation_config = {
      ...(parentRubric.evaluation_config as Record<string, unknown> | undefined),
      ...(childRubric.evaluation_config as Record<string, unknown> | undefined),
    };
  }

  if (parentRubric.iteration_config || childRubric.iteration_config) {
    (merged.rubric as Record<string, unknown>).iteration_config = {
      ...(parentRubric.iteration_config as Record<string, unknown> | undefined),
      ...(childRubric.iteration_config as Record<string, unknown> | undefined),
    };
  }

  if (Object.keys(mergedMetadata).length > 0) {
    (merged.rubric as Record<string, unknown>).metadata = mergedMetadata;
  }

  return merged;
}

/**
 * Compose multiple rubrics into a base rubric. Each ref's criteria are added
 * to the base (deduplicated by id). Weights are renormalized to sum to ~1.
 */
export function composeRubrics(
  base: OrsRubric,
  refs: OrsRubric[]
): OrsRubric {
  const criteriaMap = new Map<string, Criterion>();

  // Start with base criteria
  for (const c of base.rubric.criteria) {
    criteriaMap.set(c.id, c);
  }

  // Add criteria from each ref (dedup by id — later refs override)
  for (const ref of refs) {
    for (const c of ref.rubric.criteria) {
      if (!criteriaMap.has(c.id)) {
        criteriaMap.set(c.id, c);
      }
    }
  }

  const mergedCriteria = normalizeWeights([...criteriaMap.values()]);

  return {
    ors_version: base.ors_version,
    rubric: {
      ...base.rubric,
      criteria: mergedCriteria,
    },
  };
}
