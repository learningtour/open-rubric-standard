#!/usr/bin/env node

import { Command } from "commander";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";
import { validateCommand } from "./commands/validate.js";
import { scoreCommand } from "./commands/score.js";
import { createCommand } from "./commands/create.js";
import { compareCommand } from "./commands/compare.js";
import { convertCommand } from "./commands/convert.js";
import { composeCommand } from "./commands/compose.js";

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);
const pkg = JSON.parse(
  readFileSync(join(__dirname, "..", "..", "package.json"), "utf-8")
);

const program = new Command();

program
  .name("ors")
  .description("Open Rubric Standard (ORS) CLI — validate, score, and manage rubrics")
  .version(pkg.version);

program
  .command("validate <file>")
  .description("Validate an .ors.json file against the ORS schema")
  .option("--eval", "Validate as evaluation record instead of rubric")
  .action(validateCommand);

program
  .command("score <rubric> <evaluation>")
  .description("Calculate scores from an evaluation record against a rubric")
  .action(scoreCommand);

program
  .command("create")
  .description("Interactively create a new ORS rubric")
  .option("-o, --output <file>", "Output file path")
  .action(createCommand);

program
  .command("compare <eval1> <eval2>")
  .description("Compare two evaluation records and detect convergence")
  .action(compareCommand);

program
  .command("convert <file>")
  .description("Convert a rubric to another format (markdown, csv, json-ld)")
  .requiredOption("--to <format>", "Output format: markdown, csv, or json-ld")
  .option("-o, --output <file>", "Write output to file instead of stdout")
  .action(convertCommand);

program
  .command("compose <files...>")
  .description("Compose multiple rubric files into a single rubric")
  .action(composeCommand);

program.parse();
