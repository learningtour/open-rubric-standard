import type { OrsRubric } from "../engine/index.js";

/**
 * Escape a value for CSV (double-quote if it contains commas, quotes, or newlines).
 */
function csvEscape(value: string): string {
  if (value.includes(",") || value.includes('"') || value.includes("\n")) {
    return `"${value.replace(/"/g, '""')}"`;
  }
  return value;
}

/**
 * Convert an ORS rubric to Canvas LMS compatible CSV format.
 *
 * Canvas expects columns:
 *   Criterion Name, Rating 1 Name, Rating 1 Points, Rating 1 Description, Rating 2 Name, ...
 *
 * Each criterion is a row. Ratings are listed from highest to lowest points.
 */
export function rubricToCanvasCsv(rubric: OrsRubric): string {
  const criteria = rubric.rubric.criteria;

  // Determine the maximum number of levels across all criteria
  const maxLevels = Math.max(...criteria.map((c) => c.levels.length));

  // Build header row
  const headers: string[] = ["Criterion Name"];
  for (let i = 1; i <= maxLevels; i++) {
    headers.push(`Rating ${i} Name`);
    headers.push(`Rating ${i} Points`);
    headers.push(`Rating ${i} Description`);
  }

  const rows: string[] = [headers.map(csvEscape).join(",")];

  for (const criterion of criteria) {
    const cells: string[] = [criterion.name];

    // Sort levels from highest to lowest (Canvas convention)
    const sortedLevels = [...criterion.levels].sort(
      (a, b) => b.value - a.value
    );

    for (let i = 0; i < maxLevels; i++) {
      if (i < sortedLevels.length) {
        const level = sortedLevels[i];
        cells.push(level.label);
        cells.push(level.value.toString());
        cells.push(level.description);
      } else {
        // Pad with empty cells for criteria with fewer levels
        cells.push("");
        cells.push("");
        cells.push("");
      }
    }

    rows.push(cells.map(csvEscape).join(","));
  }

  return rows.join("\n");
}
