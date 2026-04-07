#!/usr/bin/env python3
"""
ORS Evaluation Visualizer — generates a self-contained HTML visualization
of an Open Rubric Standard evaluation JSON file.

Usage:
    python visualize_eval.py <evaluation.json> [--output file.html] [--open]

Part of the Open Rubric Standard project by LearningTour.
"""

import argparse
import json
import sys
import webbrowser
from html import escape
from pathlib import Path


def load_evaluation(path: Path) -> dict:
    """Load and validate basic structure of an ORS evaluation file."""
    with open(path, encoding="utf-8") as f:
        data = json.load(f)

    if "evaluation" not in data:
        print(f"Error: {path} does not contain an 'evaluation' key.", file=sys.stderr)
        sys.exit(1)

    if data.get("ors_version") != "1.0":
        print(
            f"Warning: expected ors_version '1.0', got '{data.get('ors_version')}'.",
            file=sys.stderr,
        )

    return data["evaluation"]


def esc(text) -> str:
    """Escape HTML, handling None gracefully."""
    if text is None:
        return ""
    return escape(str(text))


def score_color(score: float, total_scores: list[float]) -> str:
    """Return a color for a score value relative to all scores in the evaluation."""
    if not total_scores:
        return "#6B7280"
    min_s = min(total_scores)
    max_s = max(total_scores)
    if max_s == min_s:
        return "#2563EB"
    ratio = (score - min_s) / (max_s - min_s)
    if ratio <= 0.25:
        return "#DC2626"
    if ratio <= 0.5:
        return "#D97706"
    if ratio <= 0.75:
        return "#2563EB"
    return "#059669"


def score_bg(score: float, total_scores: list[float]) -> str:
    """Return a light background for a score value."""
    if not total_scores:
        return "#F3F4F6"
    min_s = min(total_scores)
    max_s = max(total_scores)
    if max_s == min_s:
        return "#EFF6FF"
    ratio = (score - min_s) / (max_s - min_s)
    if ratio <= 0.25:
        return "#FEF2F2"
    if ratio <= 0.5:
        return "#FFFBEB"
    if ratio <= 0.75:
        return "#EFF6FF"
    return "#ECFDF5"


def render_evaluation_html(evaluation: dict) -> str:
    """Generate complete self-contained HTML for an evaluation."""
    subject = evaluation.get("subject", {})
    evaluator = evaluation.get("evaluator", {})
    scores = evaluation.get("scores", [])
    feedback = evaluation.get("feedback", {})
    total_score = evaluation.get("total_score")
    passed = evaluation.get("passed")

    all_score_values = [s["score"] for s in scores]

    # Subject info
    subject_items = []
    if subject.get("name"):
        subject_items.append(f'<span class="meta-item"><strong>Name:</strong> {esc(subject["name"])}</span>')
    if subject.get("type"):
        subject_items.append(f'<span class="meta-item"><strong>Type:</strong> {esc(subject["type"])}</span>')
    if subject.get("id"):
        subject_items.append(f'<span class="meta-item"><strong>ID:</strong> {esc(subject["id"])}</span>')
    if subject.get("artifact_uri"):
        subject_items.append(
            f'<span class="meta-item"><strong>Artifact:</strong> '
            f'<a href="{esc(subject["artifact_uri"])}" class="artifact-link">{esc(subject["artifact_uri"])}</a></span>'
        )

    # Evaluator info
    evaluator_items = []
    if evaluator.get("type"):
        evaluator_items.append(f'<span class="meta-item"><strong>Type:</strong> {esc(evaluator["type"])}</span>')
    if evaluator.get("name"):
        evaluator_items.append(f'<span class="meta-item"><strong>Name:</strong> {esc(evaluator["name"])}</span>')
    if evaluator.get("model"):
        evaluator_items.append(f'<span class="meta-item"><strong>Model:</strong> {esc(evaluator["model"])}</span>')
    if evaluator.get("confidence") is not None:
        conf_pct = f'{evaluator["confidence"] * 100:.0f}%'
        evaluator_items.append(f'<span class="meta-item"><strong>Confidence:</strong> {conf_pct}</span>')

    # Total score banner
    if total_score is not None:
        pass_class = "pass" if passed else "fail"
        pass_label = "PASSED" if passed else "FAILED"
        pass_icon = "&#10003;" if passed else "&#10007;"
        total_banner = (
            f'<div class="total-score-banner {pass_class}">'
            f'<div class="total-score-value">{total_score}</div>'
            f'<div class="total-score-label">Total Score</div>'
            f'<div class="pass-indicator {pass_class}">{pass_icon} {pass_label}</div>'
            f"</div>"
        )
    else:
        total_banner = ""

    # Score cards
    score_cards = []
    for s in scores:
        color = score_color(s["score"], all_score_values)
        bg = score_bg(s["score"], all_score_values)

        level_badge = ""
        if s.get("level_label"):
            level_badge = f'<span class="badge badge-blue">{esc(s["level_label"])}</span>'

        justification_html = ""
        if s.get("justification"):
            justification_html = (
                f'<div class="justification">'
                f'<span class="justification-label">Justification:</span> {esc(s["justification"])}'
                f"</div>"
            )

        indicators_html = ""
        if s.get("indicators_observed"):
            items = "".join(f"<li>{esc(ind)}</li>" for ind in s["indicators_observed"])
            indicators_html = (
                f'<div class="observed-indicators">'
                f'<span class="indicators-label">Observed Indicators:</span>'
                f"<ul>{items}</ul>"
                f"</div>"
            )

        confidence_html = ""
        if s.get("confidence") is not None:
            conf_pct = f'{s["confidence"] * 100:.0f}%'
            confidence_html = f'<span class="confidence-badge">Confidence: {conf_pct}</span>'

        score_cards.append(
            f'<div class="score-card" style="border-left: 4px solid {color}; background: {bg};">'
            f'<div class="score-header">'
            f'<div class="score-header-left">'
            f'<span class="score-value" style="background: {color};">{s["score"]}</span>'
            f'<span class="score-criterion">{esc(s["criterion_id"])}</span>'
            f"{level_badge}"
            f"</div>"
            f"{confidence_html}"
            f"</div>"
            f"{justification_html}"
            f"{indicators_html}"
            f"</div>"
        )

    scores_html = "\n".join(score_cards)

    # Feedback section
    feedback_html = ""
    if feedback:
        parts = []

        if feedback.get("strengths"):
            items = "".join(f'<li class="strength-item">{esc(s)}</li>' for s in feedback["strengths"])
            parts.append(
                f'<div class="feedback-group">'
                f'<h3><span class="feedback-icon strength-icon">&#10003;</span> Strengths</h3>'
                f"<ul>{items}</ul>"
                f"</div>"
            )

        if feedback.get("improvements"):
            items = "".join(f'<li class="improvement-item">{esc(s)}</li>' for s in feedback["improvements"])
            parts.append(
                f'<div class="feedback-group">'
                f'<h3><span class="feedback-icon improvement-icon">&#9650;</span> Areas for Improvement</h3>'
                f"<ul>{items}</ul>"
                f"</div>"
            )

        if feedback.get("actionable_instructions"):
            items = "".join(f'<li class="action-item">{esc(s)}</li>' for s in feedback["actionable_instructions"])
            parts.append(
                f'<div class="feedback-group">'
                f'<h3><span class="feedback-icon action-icon">&#9654;</span> Actionable Instructions</h3>'
                f"<ol>{items}</ol>"
                f"</div>"
            )

        if feedback.get("priority_criteria"):
            pills = " ".join(
                f'<span class="badge badge-orange">{esc(c)}</span>'
                for c in feedback["priority_criteria"]
            )
            parts.append(
                f'<div class="feedback-group">'
                f'<h3><span class="feedback-icon priority-icon">&#9733;</span> Priority Criteria</h3>'
                f'<div class="priority-pills">{pills}</div>'
                f"</div>"
            )

        if parts:
            feedback_html = (
                f'<div class="section">'
                f"<h2>Feedback</h2>"
                f'<div class="feedback-grid">{"".join(parts)}</div>'
                f"</div>"
            )

    # Summary section
    summary_html = ""
    if evaluation.get("summary"):
        summary_html = (
            f'<div class="summary-card">'
            f'<h3>Summary</h3>'
            f'<p>{esc(evaluation["summary"])}</p>'
            f"</div>"
        )

    # Iteration info
    iteration_html = ""
    if evaluation.get("iteration") is not None:
        iter_items = [f'<span class="meta-item"><strong>Iteration:</strong> {evaluation["iteration"]}</span>']
        if evaluation.get("previous_evaluation_id"):
            iter_items.append(
                f'<span class="meta-item"><strong>Previous:</strong> '
                f'<code>{esc(evaluation["previous_evaluation_id"])}</code></span>'
            )
        iteration_html = (
            f'<div class="section">'
            f"<h2>Iteration Info</h2>"
            f'<div class="iteration-row">{" ".join(iter_items)}</div>'
            f"</div>"
        )

    # Header meta
    header_meta = []
    header_meta.append(f'<span class="meta-item"><strong>Rubric:</strong> <code>{esc(evaluation.get("rubric_id", "?"))}</code></span>')
    if evaluation.get("rubric_version"):
        header_meta.append(f'<span class="meta-item"><strong>Rubric Version:</strong> {esc(evaluation["rubric_version"])}</span>')
    if evaluation.get("timestamp"):
        header_meta.append(f'<span class="meta-item"><strong>Timestamp:</strong> {esc(evaluation["timestamp"])}</span>')

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Evaluation {esc(evaluation.get("id", ""))} — ORS</title>
<style>
*, *::before, *::after {{ box-sizing: border-box; }}
body {{
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
    background: #F8FAFC;
    color: #1E293B;
    margin: 0;
    padding: 0;
    line-height: 1.6;
}}
.container {{
    max-width: 960px;
    margin: 0 auto;
    padding: 24px 16px;
}}
.header {{
    background: linear-gradient(135deg, #065F46, #059669);
    color: white;
    padding: 32px;
    border-radius: 12px;
    margin-bottom: 24px;
}}
.header h1 {{
    margin: 0 0 4px 0;
    font-size: 24px;
    font-weight: 700;
    letter-spacing: -0.3px;
}}
.header .eval-id {{
    font-family: 'SF Mono', Monaco, 'Cascadia Code', monospace;
    font-size: 14px;
    opacity: 0.8;
    margin-bottom: 16px;
}}
.meta-row {{
    display: flex;
    flex-wrap: wrap;
    gap: 16px;
    font-size: 14px;
}}
.meta-item {{ opacity: 0.92; }}
.meta-item strong {{ opacity: 0.75; font-weight: 500; }}
.meta-item code {{
    background: rgba(255,255,255,0.15);
    padding: 1px 6px;
    border-radius: 4px;
    font-size: 13px;
}}
.artifact-link {{ color: white; }}
.info-cards {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 16px;
    margin-bottom: 24px;
}}
.info-card {{
    background: white;
    border-radius: 10px;
    padding: 20px;
    box-shadow: 0 1px 3px rgba(0,0,0,0.08);
    border: 1px solid #E2E8F0;
}}
.info-card h3 {{
    margin: 0 0 12px 0;
    font-size: 14px;
    text-transform: uppercase;
    letter-spacing: 0.5px;
    color: #64748B;
    font-weight: 700;
}}
.info-card .meta-row {{
    gap: 8px;
    flex-direction: column;
}}
.total-score-banner {{
    display: flex;
    align-items: center;
    gap: 16px;
    padding: 24px 32px;
    border-radius: 12px;
    margin-bottom: 24px;
    color: white;
}}
.total-score-banner.pass {{
    background: linear-gradient(135deg, #065F46, #059669);
}}
.total-score-banner.fail {{
    background: linear-gradient(135deg, #991B1B, #DC2626);
}}
.total-score-value {{
    font-size: 48px;
    font-weight: 800;
    line-height: 1;
}}
.total-score-label {{
    font-size: 16px;
    opacity: 0.85;
    font-weight: 500;
}}
.pass-indicator {{
    margin-left: auto;
    font-size: 18px;
    font-weight: 700;
    padding: 8px 20px;
    border-radius: 8px;
    background: rgba(255,255,255,0.2);
}}
.section {{
    margin-bottom: 24px;
}}
.section h2 {{
    font-size: 20px;
    font-weight: 700;
    color: #1E293B;
    margin: 0 0 16px 0;
    padding-bottom: 8px;
    border-bottom: 2px solid #E2E8F0;
}}
.badge {{
    display: inline-block;
    padding: 4px 12px;
    border-radius: 20px;
    font-size: 13px;
    font-weight: 600;
    white-space: nowrap;
}}
.badge-blue {{ background: #DBEAFE; color: #1E40AF; }}
.badge-green {{ background: #D1FAE5; color: #065F46; }}
.badge-gray {{ background: #F1F5F9; color: #475569; }}
.badge-orange {{ background: #FEF3C7; color: #92400E; }}
.badge-red {{ background: #FEE2E2; color: #991B1B; }}
.score-card {{
    padding: 18px 20px;
    border-radius: 10px;
    margin-bottom: 12px;
    border: 1px solid #E2E8F0;
}}
.score-header {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 8px;
    flex-wrap: wrap;
    gap: 8px;
}}
.score-header-left {{
    display: flex;
    align-items: center;
    gap: 10px;
    flex-wrap: wrap;
}}
.score-value {{
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 36px;
    height: 36px;
    border-radius: 50%;
    color: white;
    font-weight: 800;
    font-size: 16px;
    flex-shrink: 0;
}}
.score-criterion {{
    font-family: 'SF Mono', Monaco, 'Cascadia Code', monospace;
    font-size: 14px;
    font-weight: 600;
    color: #1E293B;
}}
.confidence-badge {{
    font-size: 12px;
    color: #64748B;
    background: #F1F5F9;
    padding: 4px 10px;
    border-radius: 12px;
    font-weight: 500;
}}
.justification {{
    font-size: 14px;
    color: #475569;
    margin-bottom: 8px;
    line-height: 1.5;
}}
.justification-label {{
    font-weight: 700;
    color: #1E293B;
}}
.observed-indicators {{
    font-size: 13px;
    color: #64748B;
}}
.indicators-label {{
    font-weight: 600;
    color: #475569;
}}
.observed-indicators ul {{
    margin: 4px 0 0 0;
    padding-left: 20px;
}}
.observed-indicators li {{
    margin-bottom: 2px;
}}
.summary-card {{
    background: white;
    border-radius: 10px;
    padding: 20px 24px;
    margin-bottom: 24px;
    box-shadow: 0 1px 3px rgba(0,0,0,0.08);
    border: 1px solid #E2E8F0;
}}
.summary-card h3 {{
    margin: 0 0 8px 0;
    font-size: 16px;
    color: #1E293B;
}}
.summary-card p {{
    margin: 0;
    color: #475569;
    font-size: 15px;
    line-height: 1.6;
}}
.feedback-grid {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 16px;
}}
.feedback-group {{
    background: white;
    border-radius: 10px;
    padding: 20px;
    box-shadow: 0 1px 3px rgba(0,0,0,0.08);
    border: 1px solid #E2E8F0;
}}
.feedback-group h3 {{
    margin: 0 0 12px 0;
    font-size: 15px;
    color: #1E293B;
    display: flex;
    align-items: center;
    gap: 8px;
}}
.feedback-icon {{
    font-size: 16px;
}}
.strength-icon {{ color: #059669; }}
.improvement-icon {{ color: #D97706; }}
.action-icon {{ color: #2563EB; }}
.priority-icon {{ color: #D97706; }}
.feedback-group ul, .feedback-group ol {{
    margin: 0;
    padding-left: 20px;
    font-size: 14px;
    color: #475569;
}}
.feedback-group li {{
    margin-bottom: 6px;
    line-height: 1.5;
}}
.priority-pills {{
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
}}
.iteration-row {{
    display: flex;
    flex-wrap: wrap;
    gap: 16px;
    padding: 16px 20px;
    background: white;
    border-radius: 10px;
    box-shadow: 0 1px 3px rgba(0,0,0,0.08);
    border: 1px solid #E2E8F0;
    font-size: 14px;
}}
.iteration-row code {{
    background: #F1F5F9;
    padding: 1px 6px;
    border-radius: 4px;
    font-size: 13px;
}}
.footer {{
    text-align: center;
    padding: 24px;
    font-size: 13px;
    color: #94A3B8;
    border-top: 1px solid #E2E8F0;
    margin-top: 40px;
}}
.footer a {{ color: #059669; text-decoration: none; }}
.footer a:hover {{ text-decoration: underline; }}

@media (max-width: 640px) {{
    .container {{ padding: 12px 8px; }}
    .header {{ padding: 24px 16px; }}
    .info-cards {{ grid-template-columns: 1fr; }}
    .feedback-grid {{ grid-template-columns: 1fr; }}
    .total-score-banner {{ flex-wrap: wrap; padding: 20px; }}
    .total-score-value {{ font-size: 36px; }}
}}

@media print {{
    body {{ background: white; }}
    .container {{ max-width: 100%; padding: 0; }}
    .header {{ -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
    .total-score-banner {{ -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
    .score-card {{ break-inside: avoid; page-break-inside: avoid; }}
    .feedback-group {{ break-inside: avoid; page-break-inside: avoid; }}
    .score-value {{ -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
    .badge {{ -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
}}
</style>
</head>
<body>
<div class="container">

<div class="header">
    <h1>Evaluation Report</h1>
    <div class="eval-id">{esc(evaluation.get("id", ""))}</div>
    <div class="meta-row">
        {" ".join(header_meta)}
    </div>
</div>

<div class="info-cards">
    <div class="info-card">
        <h3>Subject</h3>
        <div class="meta-row">
            {" ".join(subject_items) if subject_items else '<span class="meta-item">No subject info</span>'}
        </div>
    </div>
    <div class="info-card">
        <h3>Evaluator</h3>
        <div class="meta-row">
            {" ".join(evaluator_items) if evaluator_items else '<span class="meta-item">No evaluator info</span>'}
        </div>
    </div>
</div>

{total_banner}

{summary_html}

<div class="section">
    <h2>Criterion Scores ({len(scores)})</h2>
    {scores_html}
</div>

{feedback_html}

{iteration_html}

<div class="footer">
    Generated by <a href="https://github.com/LearningTour/open-rubric-standard">ORS Evaluation Visualizer</a> &mdash;
    Open Rubric Standard
</div>

</div>
</body>
</html>"""
    return html


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate an HTML visualization of an ORS evaluation file."
    )
    parser.add_argument(
        "evaluation",
        type=Path,
        help="Path to an ORS evaluation JSON file",
    )
    parser.add_argument(
        "--output", "-o",
        type=Path,
        default=None,
        help="Output HTML file path (default: <evaluation-stem>.html)",
    )
    parser.add_argument(
        "--open",
        action="store_true",
        dest="open_browser",
        help="Open the generated HTML in the default browser",
    )
    args = parser.parse_args()

    eval_path = args.evaluation.resolve()
    if not eval_path.exists():
        print(f"Error: file not found: {eval_path}", file=sys.stderr)
        sys.exit(1)

    evaluation = load_evaluation(eval_path)

    if args.output:
        output_path = args.output.resolve()
    else:
        stem = eval_path.stem
        output_path = eval_path.parent / f"{stem}.html"

    html = render_evaluation_html(evaluation)
    output_path.write_text(html, encoding="utf-8")
    print(f"Evaluation visualization written to: {output_path}")

    if args.open_browser:
        webbrowser.open(output_path.as_uri())


if __name__ == "__main__":
    main()
