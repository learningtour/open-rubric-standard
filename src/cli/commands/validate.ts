import { validateRubricFile, validateEvaluationFile } from "../../validator/index.js";
import chalk from "chalk";

export function validateCommand(
  file: string,
  options: { eval?: boolean }
): void {
  const result = options.eval
    ? validateEvaluationFile(file)
    : validateRubricFile(file);

  if (result.valid) {
    console.log(chalk.green("✓ Valid ORS " + (options.eval ? "evaluation" : "rubric")));
    process.exit(0);
  } else {
    console.log(chalk.red("✗ Validation failed:"));
    for (const err of result.errors) {
      console.log(
        chalk.red(`  ${err.path}: `) + chalk.yellow(err.message) + chalk.dim(` [${err.keyword}]`)
      );
    }
    process.exit(1);
  }
}
