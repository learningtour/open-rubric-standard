"""
ORS AI Bridge — Rubric to LLM Judge Prompt Generator

Converts an ORS rubric into structured evaluation prompts for LLM judges.
Supports custom judge_prompt_template from evaluation_config.

Usage:
    python -m bridge.prompt_gen <rubric.json> [--artifact "description"]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


def generate_criterion_prompt(criterion: dict[str, Any]) -> str:
    """Generate an evaluation prompt section for a single criterion.

    Args:
        criterion: A criterion object from an ORS rubric.

    Returns:
        A formatted prompt string describing the criterion and its levels.
    """
    lines: list[str] = []
    lines.append(f"### Criterion: {criterion['name']} (ID: {criterion['id']})")
    lines.append(f"**Description:** {criterion['description']}")
    lines.append(f"**Weight:** {criterion['weight']}")

    if category := criterion.get("category"):
        lines.append(f"**Category:** {category}")

    lines.append("")
    lines.append("**Scoring Levels:**")

    for level in criterion.get("levels", []):
        lines.append(f"  - **{level['label']}** (score {level['value']}): {level['description']}")

        if indicators := level.get("indicators"):
            lines.append(f"    Indicators: {', '.join(indicators)}")

        if ai_instruction := level.get("ai_instruction"):
            lines.append(f"    AI Guidance: {ai_instruction}")

    if notes := criterion.get("subject_type_notes"):
        lines.append("")
        lines.append("  **Subject-type notes:**")
        for stype, note in notes.items():
            lines.append(f"    - {stype}: {note}")

    return "\n".join(lines)


def _format_levels_for_template(criterion: dict[str, Any]) -> str:
    """Format levels as a compact string for template substitution."""
    parts: list[str] = []
    for level in criterion.get("levels", []):
        part = f"{level['label']} ({level['value']}): {level['description']}"
        if ai := level.get("ai_instruction"):
            part += f" [{ai}]"
        parts.append(part)
    return " | ".join(parts)


def _build_output_schema_instructions(rubric: dict[str, Any]) -> str:
    """Build instructions telling the LLM to return evaluation-v1 JSON."""
    rubric_data = rubric.get("rubric", rubric)
    criteria = rubric_data.get("criteria", [])
    scale = rubric_data.get("scoring", {}).get("scale", {})

    score_entries: list[str] = []
    for c in criteria:
        score_entries.append(
            f'      {{"criterion_id": "{c["id"]}", "score": <{scale.get("min", 1)}-{scale.get("max", 5)}>, '
            f'"level_label": "<matched level>", "justification": "<why this score>", '
            f'"indicators_observed": ["<indicator1>", ...], "confidence": <0.0-1.0>}}'
        )

    return f"""Your response MUST be valid JSON matching the ORS evaluation-v1 schema:
{{
  "ors_version": "1.0",
  "evaluation": {{
    "id": "ors:eval:<generate-unique-id>",
    "rubric_id": "{rubric_data.get('id', 'unknown')}",
    "rubric_version": "{rubric_data.get('version', '1.0')}",
    "subject": {{
      "type": "<human|ai|human-ai-collaboration>",
      "name": "<subject name if known>"
    }},
    "evaluator": {{
      "type": "ai",
      "model": "<your model name>",
      "confidence": <overall confidence 0.0-1.0>
    }},
    "timestamp": "<ISO 8601 timestamp>",
    "scores": [
{chr(10).join(score_entries)}
    ],
    "total_score": <weighted average>,
    "passed": <true/false based on passing_score {rubric_data.get('scoring', {}).get('passing_score', 'N/A')}>,
    "summary": "<overall evaluation summary>",
    "feedback": {{
      "strengths": ["<strength1>", ...],
      "improvements": ["<improvement1>", ...],
      "priority_criteria": ["<criterion_id>", ...],
      "actionable_instructions": ["<instruction1>", ...]
    }}
  }}
}}"""


def generate_judge_prompt(
    rubric: dict[str, Any],
    artifact_description: str = "",
) -> str:
    """Convert an ORS rubric into a structured LLM judge evaluation prompt.

    Args:
        rubric: A full ORS rubric document (with ors_version and rubric keys)
                or just the rubric object itself.
        artifact_description: Optional description of the artifact to evaluate.

    Returns:
        A complete prompt string ready to send to an LLM judge.
    """
    # Accept both top-level doc and bare rubric
    rubric_data = rubric.get("rubric", rubric)
    criteria = rubric_data.get("criteria", [])
    scoring = rubric_data.get("scoring", {})
    eval_config = rubric_data.get("evaluation_config", {})
    template = eval_config.get("judge_prompt_template")

    sections: list[str] = []

    # -- System preamble
    sections.append("# ORS Evaluation Task")
    sections.append("")
    sections.append(
        "You are an expert evaluator. Your task is to assess an artifact "
        "against the following rubric criteria. For each criterion, you must:"
    )
    sections.append("1. Determine which level best matches the artifact")
    sections.append("2. Assign a numeric score")
    sections.append("3. Provide a clear justification for the score")
    sections.append("4. List the specific indicators you observed")
    sections.append("5. Include a confidence score (0.0-1.0) for your assessment")
    sections.append("")

    # -- Rubric metadata
    sections.append(f"## Rubric: {rubric_data.get('name', 'Unknown')}")
    sections.append(f"**Description:** {rubric_data.get('description', '')}")
    sections.append(f"**Domain:** {rubric_data.get('domain', '')}")
    sections.append(
        f"**Scoring method:** {scoring.get('method', 'weighted_average')} "
        f"(scale {scoring.get('scale', {}).get('min', 1)}-{scoring.get('scale', {}).get('max', 5)})"
    )
    if passing := scoring.get("passing_score"):
        sections.append(f"**Passing score:** {passing}")
    sections.append("")

    # -- Artifact
    if artifact_description:
        sections.append("## Artifact to Evaluate")
        sections.append(artifact_description)
        sections.append("")

    # -- Criteria (use template if available, otherwise detailed format)
    sections.append("## Evaluation Criteria")
    sections.append("")

    if template:
        sections.append("*Using rubric-defined prompt template for each criterion:*")
        sections.append("")
        for criterion in criteria:
            rendered = template.replace("{criterion_name}", criterion["name"])
            rendered = rendered.replace("{criterion_description}", criterion["description"])
            rendered = rendered.replace("{levels}", _format_levels_for_template(criterion))
            sections.append(rendered)
            sections.append("")
    else:
        for criterion in criteria:
            sections.append(generate_criterion_prompt(criterion))
            sections.append("")

    # -- Output format
    sections.append("## Required Output Format")
    sections.append("")
    sections.append(_build_output_schema_instructions(rubric))
    sections.append("")

    # -- Additional instructions from eval_config
    if eval_config.get("require_justification", True):
        sections.append("**IMPORTANT:** You MUST provide a justification for every score.")
    if threshold := eval_config.get("confidence_threshold"):
        sections.append(
            f"**Confidence threshold:** Only scores with confidence >= {threshold} "
            "are considered reliable. Flag any scores below this threshold."
        )

    return "\n".join(sections)


def main() -> None:
    """CLI entry point for prompt generation."""
    parser = argparse.ArgumentParser(
        description="Generate an LLM judge prompt from an ORS rubric"
    )
    parser.add_argument("rubric", type=str, help="Path to ORS rubric JSON file")
    parser.add_argument(
        "--artifact",
        type=str,
        default="",
        help="Description of the artifact to evaluate",
    )
    args = parser.parse_args()

    rubric_path = Path(args.rubric)
    if not rubric_path.exists():
        print(f"Error: Rubric file not found: {rubric_path}", file=sys.stderr)
        sys.exit(1)

    with open(rubric_path, encoding="utf-8") as f:
        rubric = json.load(f)

    prompt = generate_judge_prompt(rubric, artifact_description=args.artifact)
    print(prompt)


if __name__ == "__main__":
    main()
