"""
ORS AI Bridge — Evaluation to Improvement Instructions

Analyzes evaluation results against rubric criteria and generates
structured feedback with prioritized improvement instructions.

Usage:
    python -m bridge.feedback <rubric.json> <evaluation.json> [--artifact "original text"]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


def _get_criterion_by_id(
    criteria: list[dict[str, Any]], criterion_id: str
) -> dict[str, Any] | None:
    """Find a criterion by its ID."""
    for c in criteria:
        if c["id"] == criterion_id:
            return c
    return None


def _get_level_by_value(
    levels: list[dict[str, Any]], value: float
) -> dict[str, Any] | None:
    """Find the level closest to a given score value."""
    if not levels:
        return None
    return min(levels, key=lambda lv: abs(lv["value"] - value))


def _get_next_level(
    levels: list[dict[str, Any]], current_value: float
) -> dict[str, Any] | None:
    """Find the next level above the current score."""
    sorted_levels = sorted(levels, key=lambda lv: lv["value"])
    for level in sorted_levels:
        if level["value"] > current_value:
            return level
    return None


def _sort_by_improvement_strategy(
    scored_criteria: list[dict[str, Any]],
    strategy: str,
) -> list[dict[str, Any]]:
    """Sort criteria according to the rubric's improvement strategy.

    Args:
        scored_criteria: List of dicts with criterion, score_entry, and gap info.
        strategy: One of lowest_score_first, highest_weight_first, all_parallel, custom.

    Returns:
        Sorted list (or original order for all_parallel/custom).
    """
    match strategy:
        case "lowest_score_first":
            return sorted(scored_criteria, key=lambda x: x["score"])
        case "highest_weight_first":
            return sorted(scored_criteria, key=lambda x: -x["weight"])
        case "all_parallel" | "custom" | _:
            return scored_criteria


def generate_feedback(
    rubric: dict[str, Any],
    evaluation: dict[str, Any],
) -> dict[str, Any]:
    """Analyze evaluation scores and generate structured improvement feedback.

    Args:
        rubric: An ORS rubric document (top-level or bare rubric object).
        evaluation: An ORS evaluation document (top-level or bare evaluation object).

    Returns:
        A feedback dict with keys: strengths, improvements, priority_criteria,
        actionable_instructions, and scored_details (extended analysis).
    """
    rubric_data = rubric.get("rubric", rubric)
    eval_data = evaluation.get("evaluation", evaluation)

    criteria = rubric_data.get("criteria", [])
    scoring = rubric_data.get("scoring", {})
    scale = scoring.get("scale", {})
    scale_max = scale.get("max", 5)
    scale_min = scale.get("min", 1)
    passing_score = scoring.get("passing_score")
    iteration_config = rubric_data.get("iteration_config", {})
    strategy = iteration_config.get("improvement_strategy", "lowest_score_first")

    scores_by_id: dict[str, dict[str, Any]] = {}
    for score_entry in eval_data.get("scores", []):
        scores_by_id[score_entry["criterion_id"]] = score_entry

    # Build analysis for each criterion
    scored_criteria: list[dict[str, Any]] = []
    for criterion in criteria:
        cid = criterion["id"]
        score_entry = scores_by_id.get(cid)
        if score_entry is None:
            continue

        score_val = score_entry["score"]
        levels = criterion.get("levels", [])
        current_level = _get_level_by_value(levels, score_val)
        next_level = _get_next_level(levels, score_val)

        scored_criteria.append({
            "criterion_id": cid,
            "criterion_name": criterion["name"],
            "description": criterion["description"],
            "weight": criterion["weight"],
            "score": score_val,
            "score_normalized": (score_val - scale_min) / (scale_max - scale_min) if scale_max > scale_min else 0,
            "current_level": current_level,
            "next_level": next_level,
            "gap_to_max": scale_max - score_val,
            "justification": score_entry.get("justification", ""),
            "confidence": score_entry.get("confidence", 1.0),
        })

    # Determine strengths (top scores) and weaknesses
    high_threshold = scale_min + (scale_max - scale_min) * 0.7
    strengths: list[str] = []
    improvements: list[str] = []
    priority_criteria: list[str] = []
    actionable_instructions: list[str] = []

    # Sort by strategy for priority ordering
    prioritized = _sort_by_improvement_strategy(scored_criteria, strategy)

    for item in prioritized:
        if item["score"] >= high_threshold:
            label = item["current_level"]["label"] if item["current_level"] else "N/A"
            strengths.append(
                f"{item['criterion_name']}: Score {item['score']}/{scale_max} ({label}) — "
                f"{item['justification']}"
            )
        else:
            improvements.append(
                f"{item['criterion_name']}: Score {item['score']}/{scale_max} — "
                f"needs improvement. {item['justification']}"
            )

            # Add to priority if below passing or in bottom half
            if passing_score and item["score"] < passing_score:
                priority_criteria.append(item["criterion_id"])
            elif item["score"] < (scale_min + scale_max) / 2:
                priority_criteria.append(item["criterion_id"])

            # Generate actionable instruction from next level
            if next_lv := item["next_level"]:
                instruction = (
                    f"[{item['criterion_name']}] To reach '{next_lv['label']}' "
                    f"(score {next_lv['value']}): {next_lv['description']}"
                )
                if ai_inst := next_lv.get("ai_instruction"):
                    instruction += f" — AI guidance: {ai_inst}"
                if indicators := next_lv.get("indicators"):
                    instruction += f" — Target indicators: {', '.join(indicators)}"
                actionable_instructions.append(instruction)

    # If no priority criteria identified yet, pick the lowest scorers
    if not priority_criteria and scored_criteria:
        sorted_by_score = sorted(scored_criteria, key=lambda x: x["score"])
        priority_criteria = [
            sc["criterion_id"] for sc in sorted_by_score[: max(1, len(sorted_by_score) // 2)]
        ]

    return {
        "strengths": strengths,
        "improvements": improvements,
        "priority_criteria": priority_criteria,
        "actionable_instructions": actionable_instructions,
        "improvement_strategy": strategy,
        "scored_details": [
            {
                "criterion_id": sc["criterion_id"],
                "criterion_name": sc["criterion_name"],
                "score": sc["score"],
                "weight": sc["weight"],
                "gap_to_max": sc["gap_to_max"],
                "current_level_label": sc["current_level"]["label"] if sc["current_level"] else None,
                "next_level_label": sc["next_level"]["label"] if sc["next_level"] else None,
            }
            for sc in prioritized
        ],
    }


def generate_refinement_prompt(
    rubric: dict[str, Any],
    evaluation: dict[str, Any],
    original_artifact: str,
) -> str:
    """Create a prompt for an LLM to refine the artifact based on evaluation feedback.

    Args:
        rubric: An ORS rubric document.
        evaluation: An ORS evaluation document.
        original_artifact: The original artifact text that was evaluated.

    Returns:
        A prompt string ready to send to an LLM for artifact refinement.
    """
    rubric_data = rubric.get("rubric", rubric)
    eval_data = evaluation.get("evaluation", evaluation)
    feedback = generate_feedback(rubric, evaluation)

    sections: list[str] = []

    sections.append("# Artifact Refinement Task")
    sections.append("")
    sections.append(
        "You are refining an artifact based on structured evaluation feedback. "
        "Your goal is to improve the artifact while preserving its strengths."
    )
    sections.append("")

    # Original artifact
    sections.append("## Original Artifact")
    sections.append(original_artifact)
    sections.append("")

    # Evaluation summary
    sections.append("## Evaluation Summary")
    total = eval_data.get("total_score", "N/A")
    passed = eval_data.get("passed", "N/A")
    sections.append(f"- **Total score:** {total}")
    sections.append(f"- **Passed:** {passed}")
    if summary := eval_data.get("summary"):
        sections.append(f"- **Summary:** {summary}")
    sections.append("")

    # Strengths to preserve
    if feedback["strengths"]:
        sections.append("## Strengths to Preserve")
        for s in feedback["strengths"]:
            sections.append(f"- {s}")
        sections.append("")

    # Areas for improvement
    if feedback["improvements"]:
        sections.append("## Areas for Improvement (Priority Order)")
        for imp in feedback["improvements"]:
            sections.append(f"- {imp}")
        sections.append("")

    # Actionable instructions
    if feedback["actionable_instructions"]:
        sections.append("## Specific Improvement Instructions")
        for idx, inst in enumerate(feedback["actionable_instructions"], 1):
            sections.append(f"{idx}. {inst}")
        sections.append("")

    # Target criteria from rubric
    sections.append("## Target Criteria Details")
    criteria = rubric_data.get("criteria", [])
    for cid in feedback["priority_criteria"]:
        for c in criteria:
            if c["id"] == cid:
                sections.append(f"### {c['name']} (weight: {c['weight']})")
                sections.append(f"{c['description']}")
                sections.append("")
                break

    # Instructions
    sections.append("## Your Task")
    sections.append(
        "Produce an improved version of the artifact that addresses the improvement "
        "areas listed above. Focus especially on the priority criteria. "
        "Preserve the identified strengths. Return the complete refined artifact."
    )

    return "\n".join(sections)


def main() -> None:
    """CLI entry point for feedback generation."""
    parser = argparse.ArgumentParser(
        description="Generate improvement feedback from an ORS evaluation"
    )
    parser.add_argument("rubric", type=str, help="Path to ORS rubric JSON file")
    parser.add_argument("evaluation", type=str, help="Path to ORS evaluation JSON file")
    parser.add_argument(
        "--artifact",
        type=str,
        default="",
        help="Original artifact text (for refinement prompt)",
    )
    args = parser.parse_args()

    rubric_path = Path(args.rubric)
    eval_path = Path(args.evaluation)

    if not rubric_path.exists():
        print(f"Error: Rubric file not found: {rubric_path}", file=sys.stderr)
        sys.exit(1)
    if not eval_path.exists():
        print(f"Error: Evaluation file not found: {eval_path}", file=sys.stderr)
        sys.exit(1)

    with open(rubric_path, encoding="utf-8") as f:
        rubric = json.load(f)
    with open(eval_path, encoding="utf-8") as f:
        evaluation = json.load(f)

    feedback = generate_feedback(rubric, evaluation)
    print("=== Feedback Analysis ===")
    print(json.dumps(feedback, indent=2, ensure_ascii=False))

    if args.artifact:
        print("\n=== Refinement Prompt ===")
        prompt = generate_refinement_prompt(rubric, evaluation, args.artifact)
        print(prompt)


if __name__ == "__main__":
    main()
