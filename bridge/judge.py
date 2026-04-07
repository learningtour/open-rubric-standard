"""
ORS AI Bridge — LLM-as-Judge Wrapper

Wraps Anthropic and OpenAI APIs to evaluate artifacts against ORS rubrics.
Uses prompt_gen internally to build evaluation prompts.

Usage:
    python -m bridge.judge <rubric.json> --artifact "text to evaluate" \\
        [--provider anthropic|openai] [--model model-name]

Environment variables:
    ANTHROPIC_API_KEY — Required for Anthropic provider
    OPENAI_API_KEY    — Required for OpenAI provider
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from bridge.prompt_gen import generate_judge_prompt, generate_criterion_prompt


def _extract_json(text: str) -> dict[str, Any]:
    """Extract JSON from LLM response text, handling markdown code blocks."""
    # Try direct parse first
    text = text.strip()
    if text.startswith("{"):
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            pass

    # Try extracting from markdown code block
    match = re.search(r"```(?:json)?\s*\n?(.*?)\n?```", text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(1).strip())
        except json.JSONDecodeError:
            pass

    # Try finding first { to last }
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        try:
            return json.loads(text[start : end + 1])
        except json.JSONDecodeError:
            pass

    raise ValueError("Could not extract valid JSON from LLM response")


def _build_template_evaluation(
    rubric_data: dict[str, Any],
    provider: str,
    model: str,
    artifact_uri: str | None = None,
) -> dict[str, Any]:
    """Build a template evaluation record when no API key is available."""
    criteria = rubric_data.get("criteria", [])
    scale = rubric_data.get("scoring", {}).get("scale", {})
    mid_score = (scale.get("min", 1) + scale.get("max", 5)) / 2

    scores = []
    for c in criteria:
        levels = c.get("levels", [])
        mid_level = levels[len(levels) // 2] if levels else {}
        scores.append({
            "criterion_id": c["id"],
            "score": mid_score,
            "level_label": mid_level.get("label", "N/A"),
            "justification": "<FILL IN: Provide justification for this score>",
            "indicators_observed": ["<FILL IN: List observed indicators>"],
            "confidence": 0.0,
        })

    subject: dict[str, Any] = {"type": "ai"}
    if artifact_uri:
        subject["artifact_uri"] = artifact_uri

    return {
        "ors_version": "1.0",
        "evaluation": {
            "id": f"ors:eval:template-{uuid.uuid4().hex[:8]}",
            "rubric_id": rubric_data.get("id", "unknown"),
            "rubric_version": rubric_data.get("version", "1.0"),
            "subject": subject,
            "evaluator": {
                "type": "ai",
                "model": f"{provider}/{model}",
                "confidence": 0.0,
            },
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "scores": scores,
            "total_score": 0.0,
            "passed": False,
            "summary": (
                f"TEMPLATE: No {provider.upper()} API key found. "
                f"Set {'ANTHROPIC_API_KEY' if provider == 'anthropic' else 'OPENAI_API_KEY'} "
                "environment variable to enable live evaluation. "
                "Fill in the score fields manually or re-run with a valid API key."
            ),
            "feedback": {
                "strengths": [],
                "improvements": [],
                "priority_criteria": [],
                "actionable_instructions": [
                    f"Set {'ANTHROPIC_API_KEY' if provider == 'anthropic' else 'OPENAI_API_KEY'} to enable AI evaluation"
                ],
            },
        },
    }


class OrsJudge:
    """LLM-as-Judge wrapper for ORS rubric evaluation.

    Supports Anthropic (Claude) and OpenAI (GPT) providers.
    Falls back to a template evaluation if API keys are not configured.

    Args:
        rubric_path: Path to an ORS rubric JSON file.
        provider: LLM provider — "anthropic" or "openai".
        model: Model identifier to use for evaluation.
    """

    def __init__(
        self,
        rubric_path: str,
        provider: str = "anthropic",
        model: str = "claude-sonnet-4-20250514",
    ) -> None:
        self.rubric_path = Path(rubric_path)
        self.provider = provider
        self.model = model

        with open(self.rubric_path, encoding="utf-8") as f:
            self.rubric_doc = json.load(f)

        self.rubric_data = self.rubric_doc.get("rubric", self.rubric_doc)
        self._client: Any = None

    def _get_api_key(self) -> str | None:
        """Retrieve the API key for the configured provider."""
        match self.provider:
            case "anthropic":
                return os.environ.get("ANTHROPIC_API_KEY")
            case "openai":
                return os.environ.get("OPENAI_API_KEY")
            case _:
                return None

    def _init_client(self) -> Any:
        """Lazily initialize the API client."""
        if self._client is not None:
            return self._client

        api_key = self._get_api_key()
        if not api_key:
            return None

        match self.provider:
            case "anthropic":
                import anthropic
                self._client = anthropic.Anthropic(api_key=api_key)
            case "openai":
                import openai
                self._client = openai.OpenAI(api_key=api_key)

        return self._client

    def _call_llm(self, prompt: str) -> str:
        """Send a prompt to the configured LLM and return the response text.

        Args:
            prompt: The full evaluation prompt.

        Returns:
            The raw response text from the LLM.

        Raises:
            RuntimeError: If the API call fails.
        """
        client = self._init_client()
        if client is None:
            raise RuntimeError(f"No API key for provider '{self.provider}'")

        match self.provider:
            case "anthropic":
                response = client.messages.create(
                    model=self.model,
                    max_tokens=4096,
                    messages=[{"role": "user", "content": prompt}],
                )
                return response.content[0].text

            case "openai":
                response = client.chat.completions.create(
                    model=self.model,
                    max_tokens=4096,
                    messages=[
                        {
                            "role": "system",
                            "content": "You are an expert evaluator. Respond only with valid JSON.",
                        },
                        {"role": "user", "content": prompt},
                    ],
                )
                return response.choices[0].message.content

            case _:
                raise ValueError(f"Unsupported provider: {self.provider}")

    def evaluate(
        self,
        artifact: str,
        artifact_uri: str | None = None,
    ) -> dict[str, Any]:
        """Evaluate an artifact against the full rubric.

        Args:
            artifact: The text content of the artifact to evaluate.
            artifact_uri: Optional URI reference to the artifact.

        Returns:
            An ORS evaluation-v1 compliant dict. If no API key is set,
            returns a template with instructions for manual completion.
        """
        if not self._get_api_key():
            result = _build_template_evaluation(
                self.rubric_data, self.provider, self.model, artifact_uri
            )
            return result

        prompt = generate_judge_prompt(self.rubric_doc, artifact_description=artifact)
        response_text = self._call_llm(prompt)
        evaluation = _extract_json(response_text)

        # Ensure artifact_uri is set if provided
        if artifact_uri:
            eval_inner = evaluation.get("evaluation", evaluation)
            subject = eval_inner.get("subject", {})
            subject["artifact_uri"] = artifact_uri

        return evaluation

    def evaluate_criterion(
        self,
        artifact: str,
        criterion_id: str,
    ) -> dict[str, Any]:
        """Evaluate an artifact against a single criterion.

        Args:
            artifact: The text content of the artifact to evaluate.
            criterion_id: The ID of the criterion to evaluate against.

        Returns:
            A CriterionScore-compatible dict with score, justification,
            indicators_observed, and confidence.

        Raises:
            ValueError: If the criterion_id is not found in the rubric.
        """
        criterion = None
        for c in self.rubric_data.get("criteria", []):
            if c["id"] == criterion_id:
                criterion = c
                break

        if criterion is None:
            raise ValueError(
                f"Criterion '{criterion_id}' not found in rubric "
                f"'{self.rubric_data.get('id', 'unknown')}'"
            )

        if not self._get_api_key():
            levels = criterion.get("levels", [])
            mid_level = levels[len(levels) // 2] if levels else {}
            scale = self.rubric_data.get("scoring", {}).get("scale", {})
            mid_score = (scale.get("min", 1) + scale.get("max", 5)) / 2
            return {
                "criterion_id": criterion_id,
                "score": mid_score,
                "level_label": mid_level.get("label", "N/A"),
                "justification": f"TEMPLATE: Set API key to enable evaluation. {self.provider.upper()}_API_KEY required.",
                "indicators_observed": [],
                "confidence": 0.0,
            }

        criterion_prompt = generate_criterion_prompt(criterion)
        scale = self.rubric_data.get("scoring", {}).get("scale", {})

        prompt = f"""# Single Criterion Evaluation

Evaluate the following artifact against this specific criterion.

## Artifact
{artifact}

## Criterion
{criterion_prompt}

## Required Output Format
Return valid JSON:
{{
  "criterion_id": "{criterion_id}",
  "score": <{scale.get("min", 1)}-{scale.get("max", 5)}>,
  "level_label": "<matched level label>",
  "justification": "<detailed justification>",
  "indicators_observed": ["<indicator1>", "<indicator2>"],
  "confidence": <0.0-1.0>
}}
"""
        response_text = self._call_llm(prompt)
        return _extract_json(response_text)


def main() -> None:
    """CLI entry point for LLM-as-Judge evaluation."""
    parser = argparse.ArgumentParser(
        description="Evaluate an artifact against an ORS rubric using an LLM judge"
    )
    parser.add_argument("rubric", type=str, help="Path to ORS rubric JSON file")
    parser.add_argument("--artifact", type=str, required=True, help="Artifact text to evaluate")
    parser.add_argument(
        "--provider",
        type=str,
        default="anthropic",
        choices=["anthropic", "openai"],
        help="LLM provider (default: anthropic)",
    )
    parser.add_argument(
        "--model",
        type=str,
        default=None,
        help="Model to use (default: provider-specific)",
    )
    parser.add_argument("--artifact-uri", type=str, default=None, help="URI of the artifact")
    args = parser.parse_args()

    rubric_path = Path(args.rubric)
    if not rubric_path.exists():
        print(f"Error: Rubric file not found: {rubric_path}", file=sys.stderr)
        sys.exit(1)

    model = args.model
    if model is None:
        model = "claude-sonnet-4-20250514" if args.provider == "anthropic" else "gpt-4o"

    judge = OrsJudge(
        rubric_path=str(rubric_path),
        provider=args.provider,
        model=model,
    )

    result = judge.evaluate(args.artifact, artifact_uri=args.artifact_uri)
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
