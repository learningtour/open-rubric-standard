import type { OrsRubric } from "../engine/index.js";

/**
 * Convert an ORS rubric to a well-formatted Markdown document.
 */
export function rubricToMarkdown(rubric: OrsRubric): string {
  const r = rubric.rubric;
  const lines: string[] = [];

  // Header
  lines.push(`# ${r.name}`);
  lines.push("");

  // Metadata
  if (r.description) {
    lines.push(`> ${r.description as string}`);
    lines.push("");
  }

  lines.push("## Metadata");
  lines.push("");
  lines.push(`| Field | Value |`);
  lines.push(`| ----- | ----- |`);
  lines.push(`| **ID** | \`${r.id}\` |`);
  if (r.version) lines.push(`| **Version** | ${r.version as string} |`);
  if (r.domain) lines.push(`| **Domain** | ${r.domain as string} |`);
  if (r.subject_type) lines.push(`| **Subject Type** | ${r.subject_type as string} |`);
  if (r.language) lines.push(`| **Language** | ${r.language as string} |`);
  if (r.author) {
    const author = r.author as { name: string; org?: string };
    const authorStr = author.org ? `${author.name} (${author.org})` : author.name;
    lines.push(`| **Author** | ${authorStr} |`);
  }
  if (r.license) lines.push(`| **License** | ${r.license as string} |`);
  lines.push("");

  // Scoring config
  lines.push("## Scoring Configuration");
  lines.push("");
  lines.push(`| Field | Value |`);
  lines.push(`| ----- | ----- |`);
  lines.push(`| **Method** | ${r.scoring.method} |`);
  lines.push(`| **Scale** | ${r.scoring.scale.min} – ${r.scoring.scale.max} |`);
  if (r.scoring.passing_score !== undefined) {
    lines.push(`| **Passing Score** | ${r.scoring.passing_score} |`);
  }
  if (r.scoring.aggregation) {
    lines.push(`| **Aggregation** | ${r.scoring.aggregation} |`);
  }
  lines.push("");

  // Criteria
  lines.push("## Criteria");
  lines.push("");

  for (const criterion of r.criteria) {
    const weightPct = (criterion.weight * 100).toFixed(1);
    lines.push(`### ${criterion.name} (${weightPct}%)`);
    lines.push("");
    if (criterion.description) {
      lines.push(`${criterion.description as string}`);
      lines.push("");
    }

    // Levels table
    lines.push(`| Level | Score | Description | Indicators |`);
    lines.push(`| ----- | ----- | ----------- | ---------- |`);
    for (const level of criterion.levels) {
      const indicators = (level.indicators as string[] | undefined)
        ? (level.indicators as string[]).join("; ")
        : "";
      lines.push(
        `| ${level.label} | ${level.value} | ${level.description} | ${indicators} |`
      );
    }
    lines.push("");
  }

  return lines.join("\n");
}
