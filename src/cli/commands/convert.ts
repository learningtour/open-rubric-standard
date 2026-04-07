import { readFileSync, writeFileSync } from "node:fs";
import { convertRubric } from "../../converters/index.js";
import type { OrsRubric } from "../../engine/index.js";
import chalk from "chalk";

export function convertCommand(
  file: string,
  options: { to: string; output?: string }
): void {
  const format = options.to as "markdown" | "csv" | "json-ld";
  const supportedFormats = ["markdown", "csv", "json-ld"];

  if (!supportedFormats.includes(format)) {
    console.error(
      chalk.red(`Error: Unsupported format "${format}". Supported: ${supportedFormats.join(", ")}`)
    );
    process.exit(1);
  }

  const rubric: OrsRubric = JSON.parse(readFileSync(file, "utf-8"));
  const output = convertRubric(rubric, format);

  if (options.output) {
    writeFileSync(options.output, output, "utf-8");
    console.log(chalk.green(`Converted rubric written to ${options.output}`));
  } else {
    console.log(output);
  }
}
