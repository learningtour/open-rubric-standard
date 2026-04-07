import { readFileSync } from "node:fs";
import { calculateScore } from "../../engine/index.js";
import type { OrsRubric, CriterionScore } from "../../engine/index.js";
import chalk from "chalk";

export function scoreCommand(rubricFile: string, evaluationFile: string): void {
  const rubric: OrsRubric = JSON.parse(readFileSync(rubricFile, "utf-8"));
  const evaluation = JSON.parse(readFileSync(evaluationFile, "utf-8"));
  const scores: CriterionScore[] = evaluation.evaluation.scores;

  const result = calculateScore(rubric, scores);

  console.log(chalk.bold("\n📊 ORS Score Report"));
  console.log(chalk.dim("─".repeat(60)));
  console.log(chalk.dim(`Rubric:  ${rubric.rubric.name}`));
  console.log(chalk.dim(`Method:  ${result.method}`));
  console.log(chalk.dim("─".repeat(60)));

  // Table header
  console.log(
    chalk.bold(
      padRight("Criterion", 30) +
        padRight("Score", 8) +
        padRight("Weight", 8) +
        padRight("Weighted", 10)
    )
  );
  console.log("─".repeat(56));

  for (const c of result.per_criterion) {
    const scoreColor = c.score >= (rubric.rubric.scoring.scale.max * 0.7) ? chalk.green :
                       c.score >= (rubric.rubric.scoring.scale.max * 0.4) ? chalk.yellow : chalk.red;
    console.log(
      padRight(c.criterion_name, 30) +
        scoreColor(padRight(c.score.toString(), 8)) +
        padRight(c.weight.toString(), 8) +
        padRight(c.weighted_score.toFixed(2), 10)
    );
  }

  console.log("─".repeat(56));

  const totalColor = result.passed ? chalk.green.bold : chalk.red.bold;
  console.log(
    padRight("TOTAL", 30) +
      totalColor(padRight(result.total_score.toString(), 8)) +
      padRight("", 8) +
      (result.passed ? chalk.green("PASS ✓") : chalk.red("FAIL ✗"))
  );

  if (rubric.rubric.scoring.passing_score !== undefined) {
    console.log(
      chalk.dim(`\nPassing score: ${rubric.rubric.scoring.passing_score}`)
    );
  }
  console.log();
}

function padRight(str: string, len: number): string {
  return str.length >= len ? str : str + " ".repeat(len - str.length);
}
