# Open Rubric Standard (ORS)

## Project Overview
Universal JSON-based rubric standard by LearningTour. Assesses human, AI, and human-AI collaboration quality.

## Tech Stack
- TypeScript (ESM, Node16 module resolution)
- ajv + ajv/dist/2020 for JSON Schema Draft 2020-12 validation
- commander for CLI
- vitest for testing
- Python 3.10+ for AI bridge and visual tools

## Commands
- `npm run build` — compile TypeScript
- `npm test` — run vitest (85 tests across 6 files)
- `node dist/cli/index.js validate <file>` — validate a rubric
- `node dist/cli/index.js score <rubric> <eval>` — calculate scores
- `node dist/cli/index.js compare <eval1> <eval2>` — compare evaluations + convergence
- `node dist/cli/index.js convert <file> --to markdown|csv|json-ld` — export rubric
- `node dist/cli/index.js compose <r1> <r2> [...]` — compose rubrics
- `node dist/cli/index.js create` — interactive rubric creation
- `python3 tools/visualize.py <rubric.ors.json> --open` — visual HTML rubric
- `python3 tools/visualize_eval.py <eval.json> --open` — visual HTML evaluation
- `python3 -m bridge.prompt_gen <rubric.json>` — generate judge prompt
- `python3 -m bridge.feedback <rubric.json> <eval.json>` — generate feedback

## Architecture
- `schema/` — JSON Schema definitions (ors-v1, evaluation-v1)
- `src/validator/` — ajv-based validation (uses createRequire for CJS interop)
- `src/engine/` — scoring engine, convergence detector, rubric composition
- `src/converters/` — markdown, CSV (Canvas), JSON-LD export
- `src/cli/` — commander-based CLI (validate, score, compare, convert, compose, create)
- `examples/` — 4 example rubrics + sample evaluation
- `bridge/` — Python AI bridge (prompt_gen, judge, feedback, ensemble, MCP server)
- `tools/` — Python visual renderers (rubric + evaluation HTML)
- `demo/srap/` — SRAP cycle demo (3 iterations with convergence)
- `tests/` — validator, engine, convergence, compose, converters, e2e tests

## Key Patterns
- ajv requires `createRequire` for CJS/ESM interop in this ESM project
- ajv/dist/2020 is needed for Draft 2020-12 schema support
- Rubric IDs follow `ors:rubric:<id>` URN format
- Evaluation IDs follow `ors:eval:<id>` URN format
- Convergence detection uses iteration_config.convergence_threshold
- Bridge modules use ANTHROPIC_API_KEY / OPENAI_API_KEY env vars
