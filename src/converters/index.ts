import type { OrsRubric } from "../engine/index.js";
export { rubricToMarkdown } from "./markdown.js";
export { rubricToCanvasCsv } from "./csv.js";

import { rubricToMarkdown } from "./markdown.js";
import { rubricToCanvasCsv } from "./csv.js";

/**
 * Convert a rubric to the specified format.
 */
export function convertRubric(
  rubric: OrsRubric,
  format: "markdown" | "csv" | "json-ld"
): string {
  switch (format) {
    case "markdown":
      return rubricToMarkdown(rubric);
    case "csv":
      return rubricToCanvasCsv(rubric);
    case "json-ld":
      return rubricToJsonLd(rubric);
    default:
      throw new Error(`Unsupported format: ${format as string}`);
  }
}

/**
 * Convert a rubric to JSON-LD format.
 */
function rubricToJsonLd(rubric: OrsRubric): string {
  const r = rubric.rubric;
  const jsonLd = {
    "@context": "https://schema.org",
    "@type": "EducationalOccupationalCredential",
    "@id": r.id,
    name: r.name,
    description: r.description,
    creator: r.author
      ? {
          "@type": "Person",
          name: (r.author as { name: string }).name,
        }
      : undefined,
    competencyRequired: r.criteria.map((c) => ({
      "@type": "DefinedTerm",
      "@id": c.id,
      name: c.name,
      description: c.description,
      additionalProperty: {
        "@type": "PropertyValue",
        name: "weight",
        value: c.weight,
      },
    })),
  };

  return JSON.stringify(jsonLd, null, 2);
}
