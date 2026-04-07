import inquirer from "inquirer";
import { writeFileSync } from "node:fs";
import { randomUUID } from "node:crypto";
import chalk from "chalk";

interface CreateOptions {
  output?: string;
}

export async function createCommand(options: CreateOptions): Promise<void> {
  console.log(chalk.bold("\n🔧 ORS Rubric Creator\n"));

  const answers = await inquirer.prompt([
    {
      type: "input",
      name: "name",
      message: "Rubric name:",
      validate: (v: string) => v.length > 0 || "Name is required",
    },
    {
      type: "input",
      name: "description",
      message: "Description:",
      validate: (v: string) => v.length > 0 || "Description is required",
    },
    {
      type: "input",
      name: "domain",
      message: "Domain (e.g., education, media-production, software):",
      validate: (v: string) => v.length > 0 || "Domain is required",
    },
    {
      type: "list",
      name: "subject_type",
      message: "Primary subject type:",
      choices: ["human", "ai", "human-ai-collaboration", "any"],
    },
    {
      type: "input",
      name: "language",
      message: "Language (BCP 47, e.g., nl, en):",
      default: "en",
    },
    {
      type: "number",
      name: "scale_min",
      message: "Scale minimum:",
      default: 1,
    },
    {
      type: "number",
      name: "scale_max",
      message: "Scale maximum:",
      default: 5,
    },
    {
      type: "number",
      name: "passing_score",
      message: "Passing score:",
      default: 3.5,
    },
    {
      type: "list",
      name: "scoring_method",
      message: "Scoring method:",
      choices: ["weighted_average", "min_threshold", "max_deficit", "custom"],
    },
    {
      type: "number",
      name: "num_criteria",
      message: "Number of criteria to define:",
      default: 3,
      validate: (v: number) => v >= 1 || "At least 1 criterion required",
    },
  ]);

  const criteria = [];
  const numCriteria = answers.num_criteria as number;

  for (let i = 0; i < numCriteria; i++) {
    console.log(chalk.dim(`\n--- Criterion ${i + 1} of ${numCriteria} ---`));

    const crit = await inquirer.prompt([
      {
        type: "input",
        name: "name",
        message: `Criterion ${i + 1} name:`,
        validate: (v: string) => v.length > 0 || "Name is required",
      },
      {
        type: "input",
        name: "description",
        message: `Criterion ${i + 1} description:`,
        validate: (v: string) => v.length > 0 || "Description is required",
      },
      {
        type: "number",
        name: "weight",
        message: `Criterion ${i + 1} weight (0-1):`,
        default: Math.round((1 / numCriteria) * 100) / 100,
      },
      {
        type: "input",
        name: "category",
        message: `Criterion ${i + 1} category (optional):`,
      },
    ]);

    criteria.push({
      id: `crit-${String(i + 1).padStart(3, "0")}`,
      name: crit.name,
      description: crit.description,
      weight: crit.weight,
      ...(crit.category ? { category: crit.category } : {}),
      levels: [
        {
          value: answers.scale_min,
          label: "Novice",
          description: `Below expectations for ${crit.name.toLowerCase()}`,
          indicators: [],
          ai_instruction: `Output shows no proficiency in ${crit.name.toLowerCase()}`,
        },
        {
          value: Math.round(((answers.scale_min as number) + (answers.scale_max as number)) / 2),
          label: "Proficient",
          description: `Meets expectations for ${crit.name.toLowerCase()}`,
          indicators: [],
          ai_instruction: `Output demonstrates competent ${crit.name.toLowerCase()}`,
        },
        {
          value: answers.scale_max,
          label: "Expert",
          description: `Exceeds expectations for ${crit.name.toLowerCase()}`,
          indicators: [],
          ai_instruction: `Output demonstrates exceptional ${crit.name.toLowerCase()}`,
        },
      ],
    });
  }

  const now = new Date().toISOString();
  const rubric = {
    $schema: "https://open-rubric-standard.org/v1/schema.json",
    ors_version: "1.0",
    rubric: {
      id: `ors:rubric:${randomUUID()}`,
      name: answers.name,
      description: answers.description,
      version: "1.0",
      created: now,
      modified: now,
      author: { name: "ORS Creator" },
      domain: answers.domain,
      subject_type: answers.subject_type,
      tags: [],
      language: answers.language,
      license: "CC-BY-4.0",
      scoring: {
        method: answers.scoring_method,
        scale: { min: answers.scale_min, max: answers.scale_max },
        passing_score: answers.passing_score,
        aggregation: "per_criterion" as const,
      },
      criteria,
    },
  };

  const outputFile =
    options.output ??
    `${(answers.name as string).toLowerCase().replace(/\s+/g, "-")}.ors.json`;
  writeFileSync(outputFile, JSON.stringify(rubric, null, 2) + "\n");
  console.log(chalk.green(`\n✓ Rubric saved to ${outputFile}`));
}
