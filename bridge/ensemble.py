"""
ORS AI Bridge — Bias Mitigation & Multi-Judge Ensemble

Runs multiple LLM judges with position shuffling and aggregates
scores using configurable methods (mean, median, majority_vote).

Usage:
    python -m bridge.ensemble <rubric.json> --artifact "text" \\
        [--judges 3] [--method mean|median|majority_vote]
"""

from __future__ import annotations

import argparse
import copy
import json
import random
import statistics
import sys
from collections import Counter
from pathlib import Path
from typing import Any

from bridge.judge import OrsJudge


def shuffle_levels(criterion: dict[str, Any]) -> dict[str, Any]:
    """Return a copy of the criterion with its levels in random order.

    Position shuffling mitigates the tendency of LLMs to favor options
    presented first or last in a prompt.

    Args:
        criterion: A criterion object from an ORS rubric.

    Returns:
        A deep copy with levels randomly shuffled.
    """
    result = copy.deepcopy(criterion)
    levels = result.get("levels", [])
    random.shuffle(levels)
    result["levels"] = levels
    return result


def aggregate_scores(
    evaluations: list[dict[str, Any]],
    method: str = "mean",
) -> dict[str, Any]:
    """Aggregate multiple evaluation results into a single consensus evaluation.

    Args:
        evaluations: List of ORS evaluation-v1 dicts (top-level or bare).
        method: Aggregation method — "mean", "median", or "majority_vote".

    Returns:
        A merged evaluation dict with aggregated scores and outlier flags.

    Raises:
        ValueError: If evaluations list is empty or method is unknown.
    """
    if not evaluations:
        raise ValueError("Cannot aggregate empty evaluations list")

    if method not in ("mean", "median", "majority_vote"):
        raise ValueError(f"Unknown aggregation method: {method}")

    # Normalize to inner evaluation dicts
    eval_datas = [e.get("evaluation", e) for e in evaluations]

    # Collect scores per criterion
    criterion_scores: dict[str, list[dict[str, Any]]] = {}
    for eval_data in eval_datas:
        for score_entry in eval_data.get("scores", []):
            cid = score_entry["criterion_id"]
            criterion_scores.setdefault(cid, []).append(score_entry)

    # Aggregate each criterion
    aggregated_scores: list[dict[str, Any]] = []

    for cid, entries in criterion_scores.items():
        values = [e["score"] for e in entries]
        confidences = [e.get("confidence", 1.0) for e in entries]

        match method:
            case "mean":
                agg_score = statistics.mean(values)
            case "median":
                agg_score = statistics.median(values)
            case "majority_vote":
                # Round to nearest integer for voting
                rounded = [round(v) for v in values]
                counter = Counter(rounded)
                agg_score = float(counter.most_common(1)[0][0])

        # Outlier detection (>1.5 std deviations from mean if enough judges)
        outliers: list[int] = []
        if len(values) >= 3:
            mean_val = statistics.mean(values)
            stdev_val = statistics.stdev(values)
            if stdev_val > 0:
                for idx, v in enumerate(values):
                    if abs(v - mean_val) > 1.5 * stdev_val:
                        outliers.append(idx)

        # Collect all justifications
        justifications = [e.get("justification", "") for e in entries if e.get("justification")]

        # Collect all observed indicators, deduplicated
        all_indicators: list[str] = []
        seen_indicators: set[str] = set()
        for e in entries:
            for ind in e.get("indicators_observed", []):
                if ind not in seen_indicators:
                    all_indicators.append(ind)
                    seen_indicators.add(ind)

        # Pick the level label from the entry closest to the aggregated score
        closest_entry = min(entries, key=lambda e: abs(e["score"] - agg_score))

        aggregated_scores.append({
            "criterion_id": cid,
            "score": round(agg_score, 2),
            "level_label": closest_entry.get("level_label", ""),
            "justification": (
                f"Aggregated ({method}) from {len(entries)} judges. "
                + " | ".join(justifications[:3])  # Keep concise
            ),
            "indicators_observed": all_indicators,
            "confidence": round(statistics.mean(confidences), 2),
            "judge_scores": values,
            "outlier_judges": outliers,
            "score_spread": round(max(values) - min(values), 2) if len(values) > 1 else 0.0,
        })

    # Build the merged evaluation
    base_eval = eval_datas[0]

    # Compute total score (weighted average if weights available)
    total_score = statistics.mean([s["score"] for s in aggregated_scores])

    return {
        "ors_version": "1.0",
        "evaluation": {
            "id": base_eval.get("id", "ors:eval:ensemble"),
            "rubric_id": base_eval.get("rubric_id", "unknown"),
            "rubric_version": base_eval.get("rubric_version", "1.0"),
            "subject": base_eval.get("subject", {"type": "ai"}),
            "evaluator": {
                "type": "ai",
                "name": f"ensemble-{method}-{len(evaluations)}-judges",
                "confidence": round(
                    statistics.mean([s["confidence"] for s in aggregated_scores]), 2
                ),
            },
            "timestamp": base_eval.get("timestamp", ""),
            "scores": aggregated_scores,
            "total_score": round(total_score, 2),
            "passed": base_eval.get("passed"),
            "summary": (
                f"Ensemble evaluation ({method}) from {len(evaluations)} judges. "
                f"Aggregated total: {round(total_score, 2)}"
            ),
            "metadata": {
                "ensemble_method": method,
                "judge_count": len(evaluations),
                "position_shuffling": True,
            },
        },
    }


class JudgeEnsemble:
    """Multi-judge evaluator with bias mitigation.

    Runs multiple LLM judges (optionally with position-shuffled level ordering)
    and aggregates their scores to produce a consensus evaluation.

    Args:
        rubric_path: Path to an ORS rubric JSON file.
        judge_count: Number of judges to run (default: 3).
    """

    def __init__(self, rubric_path: str, judge_count: int = 3) -> None:
        self.rubric_path = Path(rubric_path)
        self.judge_count = judge_count

        with open(self.rubric_path, encoding="utf-8") as f:
            self.rubric_doc = json.load(f)

        self.rubric_data = self.rubric_doc.get("rubric", self.rubric_doc)

        # Read bias mitigation config from rubric
        eval_config = self.rubric_data.get("evaluation_config", {})
        bias_config = eval_config.get("bias_mitigation", {})
        self.position_shuffling = bias_config.get("position_shuffling", True)
        self.aggregation_method = bias_config.get("aggregation_method", "mean")

        # Override judge_count from rubric if configured
        if rubric_count := bias_config.get("judge_count"):
            self.judge_count = rubric_count

    def _build_shuffled_rubric(self) -> dict[str, Any]:
        """Create a rubric copy with shuffled criterion levels.

        Returns:
            A deep copy of the rubric document with levels randomly reordered
            in each criterion.
        """
        doc = copy.deepcopy(self.rubric_doc)
        rubric_data = doc.get("rubric", doc)
        rubric_data["criteria"] = [
            shuffle_levels(c) for c in rubric_data.get("criteria", [])
        ]
        return doc

    def evaluate(
        self,
        artifact: str,
        provider: str = "anthropic",
        model: str | None = None,
        method: str | None = None,
    ) -> dict[str, Any]:
        """Run multiple judges and aggregate their scores.

        Args:
            artifact: The artifact text to evaluate.
            provider: LLM provider for the judges.
            model: Model identifier (defaults to provider-specific default).
            method: Aggregation method override (default from rubric config).

        Returns:
            An aggregated ORS evaluation-v1 dict with ensemble metadata.
        """
        if model is None:
            model = "claude-sonnet-4-20250514" if provider == "anthropic" else "gpt-4o"

        agg_method = method or self.aggregation_method
        evaluations: list[dict[str, Any]] = []

        for i in range(self.judge_count):
            # Create a temporary rubric file with shuffled levels for each judge
            if self.position_shuffling:
                shuffled_doc = self._build_shuffled_rubric()
            else:
                shuffled_doc = self.rubric_doc

            # Write temp rubric for the judge (uses the same path mechanism)
            import tempfile

            with tempfile.NamedTemporaryFile(
                mode="w", suffix=".json", delete=False, encoding="utf-8"
            ) as tmp:
                json.dump(shuffled_doc, tmp, ensure_ascii=False)
                tmp_path = tmp.name

            try:
                judge = OrsJudge(
                    rubric_path=tmp_path,
                    provider=provider,
                    model=model,
                )
                result = judge.evaluate(artifact)
                evaluations.append(result)
            finally:
                Path(tmp_path).unlink(missing_ok=True)

        return aggregate_scores(evaluations, method=agg_method)


def main() -> None:
    """CLI entry point for ensemble evaluation."""
    parser = argparse.ArgumentParser(
        description="Run multi-judge ensemble evaluation with bias mitigation"
    )
    parser.add_argument("rubric", type=str, help="Path to ORS rubric JSON file")
    parser.add_argument("--artifact", type=str, required=True, help="Artifact text to evaluate")
    parser.add_argument(
        "--judges", type=int, default=3, help="Number of judges (default: 3)"
    )
    parser.add_argument(
        "--method",
        type=str,
        default=None,
        choices=["mean", "median", "majority_vote"],
        help="Aggregation method (default: from rubric config or mean)",
    )
    parser.add_argument(
        "--provider",
        type=str,
        default="anthropic",
        choices=["anthropic", "openai"],
        help="LLM provider (default: anthropic)",
    )
    parser.add_argument("--model", type=str, default=None, help="Model to use")
    args = parser.parse_args()

    rubric_path = Path(args.rubric)
    if not rubric_path.exists():
        print(f"Error: Rubric file not found: {rubric_path}", file=sys.stderr)
        sys.exit(1)

    ensemble = JudgeEnsemble(rubric_path=str(rubric_path), judge_count=args.judges)
    result = ensemble.evaluate(
        artifact=args.artifact,
        provider=args.provider,
        model=args.model,
        method=args.method,
    )

    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
