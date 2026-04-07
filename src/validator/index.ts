import { createRequire } from "node:module";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";

const require = createRequire(import.meta.url);
const Ajv2020 = require("ajv/dist/2020");
const addFormats = require("ajv-formats");

type AjvErrorObject = { instancePath: string; message?: string; keyword: string };

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);

const SCHEMA_DIR = join(__dirname, "..", "..", "schema");

export interface ValidationResult {
  valid: boolean;
  errors: ValidationError[];
}

export interface ValidationError {
  path: string;
  message: string;
  keyword: string;
}

function createAjv() {
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const Ajv = (Ajv2020 as any).default ?? Ajv2020;
  const ajv = new Ajv({ allErrors: true, strict: false });
  const fmt = (addFormats as any).default ?? addFormats;
  fmt(ajv);
  return ajv;
}

function loadSchema(filename: string): object {
  const raw = readFileSync(join(SCHEMA_DIR, filename), "utf-8");
  return JSON.parse(raw);
}

function mapErrors(errors: AjvErrorObject[] | null | undefined): ValidationError[] {
  return (errors ?? []).map((err) => ({
    path: err.instancePath || "/",
    message: err.message ?? "Unknown validation error",
    keyword: err.keyword,
  }));
}

export function validateRubric(data: unknown): ValidationResult {
  const ajv = createAjv();
  const schema = loadSchema("ors-v1.schema.json");
  const validate = ajv.compile(schema);
  const valid = validate(data);

  return valid
    ? { valid: true, errors: [] }
    : { valid: false, errors: mapErrors(validate.errors) };
}

export function validateEvaluation(data: unknown): ValidationResult {
  const ajv = createAjv();
  const schema = loadSchema("evaluation-v1.schema.json");
  const validate = ajv.compile(schema);
  const valid = validate(data);

  return valid
    ? { valid: true, errors: [] }
    : { valid: false, errors: mapErrors(validate.errors) };
}

export function validateRubricFile(filePath: string): ValidationResult {
  const raw = readFileSync(filePath, "utf-8");
  let data: unknown;
  try {
    data = JSON.parse(raw);
  } catch {
    return {
      valid: false,
      errors: [{ path: "/", message: "Invalid JSON", keyword: "parse" }],
    };
  }
  return validateRubric(data);
}

export function validateEvaluationFile(filePath: string): ValidationResult {
  const raw = readFileSync(filePath, "utf-8");
  let data: unknown;
  try {
    data = JSON.parse(raw);
  } catch {
    return {
      valid: false,
      errors: [{ path: "/", message: "Invalid JSON", keyword: "parse" }],
    };
  }
  return validateEvaluation(data);
}
