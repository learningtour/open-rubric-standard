import { describe, it, expect } from "vitest";
import { rubricToMarkdown } from "../src/converters/markdown.js";
import { rubricToCanvasCsv } from "../src/converters/csv.js";
import { convertRubric } from "../src/converters/index.js";
import type { OrsRubric } from "../src/engine/index.js";

function makeRubric(): OrsRubric {
  return {
    ors_version: "1.0",
    rubric: {
      id: "ors:rubric:test",
      name: "Test Rubric",
      description: "A test rubric for converters",
      version: "1.0",
      domain: "testing",
      subject_type: "human",
      language: "en",
      author: { name: "Test Author", org: "TestCo" },
      license: "MIT",
      scoring: {
        method: "weighted_average",
        scale: { min: 1, max: 5 },
        passing_score: 3.5,
        aggregation: "per_criterion",
      },
      criteria: [
        {
          id: "c1",
          name: "Quality",
          description: "Overall quality assessment",
          weight: 0.6,
          levels: [
            {
              value: 1,
              label: "Poor",
              description: "Below expectations",
              indicators: ["Major issues", "Incomplete work"],
            },
            {
              value: 3,
              label: "Good",
              description: "Meets expectations",
              indicators: ["Solid work", "Minor issues only"],
            },
            {
              value: 5,
              label: "Excellent",
              description: "Exceeds expectations",
              indicators: ["Outstanding", "No issues"],
            },
          ],
        },
        {
          id: "c2",
          name: "Speed",
          description: "Time efficiency",
          weight: 0.4,
          levels: [
            {
              value: 1,
              label: "Slow",
              description: "Significantly over time",
            },
            {
              value: 5,
              label: "Fast",
              description: "Well within time",
            },
          ],
        },
      ],
    },
  };
}

describe("rubricToMarkdown", () => {
  it("contains the rubric name as heading", () => {
    const md = rubricToMarkdown(makeRubric());
    expect(md).toContain("# Test Rubric");
  });

  it("contains the description", () => {
    const md = rubricToMarkdown(makeRubric());
    expect(md).toContain("A test rubric for converters");
  });

  it("contains metadata section", () => {
    const md = rubricToMarkdown(makeRubric());
    expect(md).toContain("## Metadata");
    expect(md).toContain("`ors:rubric:test`");
    expect(md).toContain("testing");
    expect(md).toContain("Test Author (TestCo)");
  });

  it("contains scoring configuration", () => {
    const md = rubricToMarkdown(makeRubric());
    expect(md).toContain("## Scoring Configuration");
    expect(md).toContain("weighted_average");
    expect(md).toContain("1 – 5");
    expect(md).toContain("3.5");
  });

  it("contains criteria sections with levels table", () => {
    const md = rubricToMarkdown(makeRubric());
    expect(md).toContain("### Quality (60.0%)");
    expect(md).toContain("### Speed (40.0%)");
    expect(md).toContain("| Poor | 1 |");
    expect(md).toContain("| Excellent | 5 |");
  });

  it("shows indicators in level tables", () => {
    const md = rubricToMarkdown(makeRubric());
    expect(md).toContain("Major issues; Incomplete work");
  });

  it("handles levels without indicators", () => {
    const md = rubricToMarkdown(makeRubric());
    // Speed criterion levels have no indicators
    expect(md).toContain("| Slow | 1 | Significantly over time |  |");
  });
});

describe("rubricToCanvasCsv", () => {
  it("starts with a header row", () => {
    const csv = rubricToCanvasCsv(makeRubric());
    const firstLine = csv.split("\n")[0];
    expect(firstLine).toContain("Criterion Name");
    expect(firstLine).toContain("Rating 1 Name");
    expect(firstLine).toContain("Rating 1 Points");
    expect(firstLine).toContain("Rating 1 Description");
  });

  it("has one row per criterion plus header", () => {
    const csv = rubricToCanvasCsv(makeRubric());
    const lines = csv.split("\n");
    // header + 2 criteria = 3 lines
    expect(lines).toHaveLength(3);
  });

  it("sorts levels from highest to lowest", () => {
    const csv = rubricToCanvasCsv(makeRubric());
    const qualityRow = csv.split("\n")[1];
    // First rating should be Excellent (5), then Good (3), then Poor (1)
    expect(qualityRow).toContain("Excellent");
    const excellentIdx = qualityRow.indexOf("Excellent");
    const goodIdx = qualityRow.indexOf("Good");
    const poorIdx = qualityRow.indexOf("Poor");
    expect(excellentIdx).toBeLessThan(goodIdx);
    expect(goodIdx).toBeLessThan(poorIdx);
  });

  it("pads criteria with fewer levels", () => {
    const csv = rubricToCanvasCsv(makeRubric());
    const header = csv.split("\n")[0];
    // Max levels is 3 (Quality has 3), so header should have Rating 3 columns
    expect(header).toContain("Rating 3 Name");
  });

  it("escapes values with commas", () => {
    const rubric = makeRubric();
    rubric.rubric.criteria[0].levels[0].description =
      "Below expectations, needs work";
    const csv = rubricToCanvasCsv(rubric);
    expect(csv).toContain('"Below expectations, needs work"');
  });
});

describe("convertRubric", () => {
  it("dispatches to markdown converter", () => {
    const result = convertRubric(makeRubric(), "markdown");
    expect(result).toContain("# Test Rubric");
  });

  it("dispatches to csv converter", () => {
    const result = convertRubric(makeRubric(), "csv");
    expect(result).toContain("Criterion Name");
  });

  it("dispatches to json-ld converter", () => {
    const result = convertRubric(makeRubric(), "json-ld");
    const parsed = JSON.parse(result);
    expect(parsed["@context"]).toBe("https://schema.org");
    expect(parsed["@type"]).toBe("EducationalOccupationalCredential");
    expect(parsed.name).toBe("Test Rubric");
    expect(parsed.competencyRequired).toHaveLength(2);
  });

  it("throws for unsupported format", () => {
    expect(() =>
      convertRubric(makeRubric(), "xml" as "markdown")
    ).toThrow("Unsupported format");
  });
});
