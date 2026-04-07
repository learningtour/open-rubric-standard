import { readFileSync } from "node:fs";
import { composeRubrics } from "../../engine/compose.js";
import type { OrsRubric } from "../../engine/index.js";
import chalk from "chalk";

export function composeCommand(files: string[]): void {
  if (files.length < 2) {
    console.error(chalk.red("Error: At least 2 rubric files are required for composition."));
    process.exit(1);
  }

  const rubrics: OrsRubric[] = files.map((f) =>
    JSON.parse(readFileSync(f, "utf-8"))
  );

  const [base, ...refs] = rubrics;
  const composed = composeRubrics(base, refs);

  console.log(JSON.stringify(composed, null, 2));
}
