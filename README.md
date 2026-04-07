# Open Rubric Standard (ORS)

**Universal JSON-based rubric format that makes quality measurable — for humans, AI, and human-AI collaboration.**

[![CI](https://github.com/learningtour/open-rubric-standard/actions/workflows/ci.yml/badge.svg)](https://github.com/learningtour/open-rubric-standard/actions/workflows/ci.yml)
[![npm](https://img.shields.io/npm/v/@learningtour/ors)](https://www.npmjs.com/package/@learningtour/ors)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Schema License: CC-BY-4.0](https://img.shields.io/badge/Schema-CC--BY--4.0-green.svg)](LICENSE)

---

## Why ORS?

Existing standards each miss critical elements. ORS is the first to combine all of:

1. **Formal machine-readable schema** — JSON Schema Draft 2020-12 with unlimited criteria and levels
2. **Weighted scoring** — configurable methods (weighted average, min threshold, max deficit, custom)
3. **Dual evaluation instructions** — human-readable descriptions + machine-actionable `ai_instruction` per level
4. **Iterative feedback loops** — built-in versioning, evaluation history, and convergence detection
5. **Rubric composition** — `extends` inheritance and `composable_refs` for modular rubrics
6. **Subject agnosticism** — assess humans, AI agents, or human-AI collaboration with the same rubric

## Quick Start

```bash
npm install @learningtour/ors
```

### CLI

```bash
# Validate a rubric
ors validate my-rubric.ors.json

# Score an evaluation
ors score my-rubric.ors.json evaluation.json

# Compare evaluations (iteration tracking)
ors compare eval-iter1.json eval-iter2.json

# Convert to other formats
ors convert my-rubric.ors.json --to markdown
ors convert my-rubric.ors.json --to csv --output rubric.csv

# Compose rubrics
ors compose base.ors.json extension.ors.json

# Create a rubric interactively
ors create
```

### Programmatic API

```typescript
import {
  validateRubric,
  calculateScore,
  compareEvaluations,
  detectConvergence,
  rubricToMarkdown,
  composeRubrics,
} from "@learningtour/ors";

// Validate
const result = validateRubric(rubricData);
if (result.valid) {
  console.log("Rubric is valid!");
}

// Score
const score = calculateScore(rubric, evaluationScores);
console.log(`Total: ${score.total_score}, Passed: ${score.passed}`);

// Track convergence across iterations
const convergence = detectConvergence([eval1, eval2, eval3]);
if (convergence.converged) {
  console.log("Improvement has stalled — stop iterating");
}

// Export to Markdown
const markdown = rubricToMarkdown(rubric);

// Compose rubrics
const combined = composeRubrics(baseRubric, [extensionRubric]);
```

## Schema

ORS defines two JSON Schema (Draft 2020-12) files:

### Rubric Schema (`schema/ors-v1.schema.json`)

```json
{
  "ors_version": "1.0",
  "rubric": {
    "id": "ors:rubric:my-rubric",
    "name": "My Assessment Rubric",
    "subject_type": "any",
    "scoring": {
      "method": "weighted_average",
      "scale": { "min": 1, "max": 5 },
      "passing_score": 3.5
    },
    "criteria": [
      {
        "id": "quality",
        "name": "Quality",
        "weight": 0.6,
        "levels": [
          { "value": 1, "label": "Novice", "description": "..." },
          { "value": 5, "label": "Expert", "description": "..." }
        ]
      }
    ]
  }
}
```

### Evaluation Schema (`schema/evaluation-v1.schema.json`)

```json
{
  "ors_version": "1.0",
  "evaluation": {
    "id": "ors:eval:my-eval",
    "rubric_id": "ors:rubric:my-rubric",
    "subject": { "type": "ai", "name": "My AI Agent" },
    "evaluator": { "type": "ai", "model": "claude-sonnet-4-20250514" },
    "scores": [
      {
        "criterion_id": "quality",
        "score": 4,
        "justification": "Strong performance with clear evidence of..."
      }
    ]
  }
}
```

## Scoring Methods

| Method | Description |
|--------|-------------|
| `weighted_average` | Sum of (score x weight) per criterion |
| `min_threshold` | Total = minimum score across all criteria |
| `max_deficit` | Total = scale.max - largest deficit |
| `custom` | Custom formula (falls back to weighted average) |

## Convergence Detection

ORS tracks improvement across iterative evaluations (SRAP cycle):

```
Generate → Evaluate → Refine → Re-evaluate → ... → Converge
```

When the score delta between iterations drops below `convergence_threshold`, ORS signals that further iteration is unlikely to yield meaningful improvement.

## AI Bridge (Python)

The `bridge/` directory provides Python tools for AI-powered evaluation:

```bash
# Generate a judge prompt from a rubric
python -m bridge.prompt_gen rubric.ors.json

# Run LLM-as-judge evaluation
python -m bridge.judge rubric.ors.json --artifact "text to evaluate"

# Generate improvement feedback
python -m bridge.feedback rubric.ors.json evaluation.json

# Multi-judge ensemble with bias mitigation
python -m bridge.ensemble rubric.ors.json --artifact "text" --judges 3
```

## Visual Rubric Renderer

Generate beautiful HTML visualizations of rubrics:

```bash
python tools/visualize.py examples/media-production.ors.json --open
python tools/visualize_eval.py examples/sample-evaluation.json --open
```

## Converters

Export rubrics to other formats:

| Format | Command | Use Case |
|--------|---------|----------|
| Markdown | `ors convert rubric.json --to markdown` | Documentation, README |
| Canvas CSV | `ors convert rubric.json --to csv` | Canvas LMS import |
| JSON-LD | `ors convert rubric.json --to json-ld` | 1EdTech CASE interop |

## Examples

Four domain-specific example rubrics are included:

- **Media Production** (`examples/media-production.ors.json`) — Documentary quality assessment (Dutch)
- **Software Quality** (`examples/software-quality.ors.json`) — Code review rubric
- **Education Interview** (`examples/education-interview.ors.json`) — Interview assessment (Dutch)
- **Human-AI Collaboration** (`examples/human-ai-collab.ors.json`) — Collaboration quality

## SRAP Demo

The `demo/srap/` directory contains a complete Self-Refining Agentic Production cycle:

```bash
npm run build && bash demo/srap/run-demo.sh
```

Shows 3 iterations of a writing quality assessment, with convergence detected at iteration 3.

## Design Principles

1. **Unlimited** — No limit on criteria or levels
2. **Subject-agnostic** — Human, AI, or human-AI collaboration
3. **Machine-first, human-readable** — JSON primary, always legible
4. **Weighted and configurable** — Criteria have weights, scoring is configurable
5. **Iterative** — Built-in versioning and feedback loops
6. **Composable** — Rubrics can extend and reference each other
7. **Domain-agnostic** — Education, media, software, or any other domain

## Ecosystem

ORS is a [LearningTour](https://learningtour.nl) initiative and the core of the AgentTrainer framework:

- **AgentTrainer** — Uses ORS for Diagnostic Assessment and Formative Evaluation
- **SRAP** — Self-Refining Agentic Production uses `iteration_config` for generate-evaluate-refine cycles
- **Agentic Production Leergang** — Teaches ORS rubric design as a core skill

## License

- Code: [MIT](LICENSE)
- Schema & specification: [CC-BY-4.0](LICENSE)

---

Built by [LearningTour](https://learningtour.nl)
