import { readFileSync } from "node:fs";
import { compareEvaluations } from "../../engine/index.js";
import { detectConvergence } from "../../engine/convergence.js";
import type { EvaluationRecord } from "../../engine/index.js";
import chalk from "chalk";

export function compareCommand(evalFile1: string, evalFile2: string): void {
  const eval1: EvaluationRecord = JSON.parse(
    readFileSync(evalFile1, "utf-8")
  );
  const eval2: EvaluationRecord = JSON.parse(
    readFileSync(evalFile2, "utf-8")
  );

  const result = compareEvaluations(eval1, eval2);

  console.log(chalk.bold("\n📈 ORS Evaluation Comparison"));
  console.log(chalk.dim("─".repeat(60)));
  console.log(chalk.dim(`Eval 1:  ${eval1.evaluation.id}`));
  console.log(chalk.dim(`Eval 2:  ${eval2.evaluation.id}`));
  console.log(chalk.dim("─".repeat(60)));

  // Table header
  console.log(
    chalk.bold(
      padRight("Criterion", 30) +
        padRight("Before", 10) +
        padRight("After", 10) +
        padRight("Delta", 10)
    )
  );
  console.log("─".repeat(60));

  const scores1Map = new Map(
    eval1.evaluation.scores.map((s) => [s.criterion_id, s.score])
  );
  const scores2Map = new Map(
    eval2.evaluation.scores.map((s) => [s.criterion_id, s.score])
  );

  for (const pc of result.per_criterion) {
    const before = scores1Map.get(pc.criterion_id) ?? 0;
    const after = scores2Map.get(pc.criterion_id) ?? 0;
    const deltaStr =
      pc.delta > 0 ? `+${pc.delta}` : pc.delta === 0 ? "0" : `${pc.delta}`;
    const deltaColor =
      pc.delta > 0 ? chalk.green : pc.delta < 0 ? chalk.red : chalk.dim;

    console.log(
      padRight(pc.criterion_id, 30) +
        padRight(before.toString(), 10) +
        padRight(after.toString(), 10) +
        deltaColor(padRight(deltaStr, 10))
    );
  }

  console.log("─".repeat(60));

  const totalDelta =
    result.delta > 0
      ? `+${result.delta}`
      : result.delta === 0
        ? "0"
        : `${result.delta}`;
  const totalColor = result.improved
    ? chalk.green.bold
    : result.delta < 0
      ? chalk.red.bold
      : chalk.dim.bold;

  console.log(
    padRight("TOTAL DELTA", 30) +
      padRight("", 10) +
      padRight("", 10) +
      totalColor(padRight(totalDelta, 10))
  );

  console.log(
    result.improved
      ? chalk.green.bold("\n↑ Improved")
      : result.delta < 0
        ? chalk.red.bold("\n↓ Regressed")
        : chalk.dim("\n→ No change")
  );

  // Convergence check
  const convergence = detectConvergence([eval1, eval2]);
  if (convergence.converged) {
    console.log(
      chalk.yellow(
        `\n⚠ Convergence detected: improvement (${convergence.recentDelta.toFixed(3)}) is below threshold (${convergence.threshold})`
      )
    );
  }

  console.log();
}

function padRight(str: string, len: number): string {
  return str.length >= len ? str : str + " ".repeat(len - str.length);
}
