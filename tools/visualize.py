#!/usr/bin/env python3
"""
ORS Rubric Visualizer — generates a self-contained HTML visualization
of an Open Rubric Standard (.ors.json) rubric file.

Usage:
    python visualize.py <rubric.ors.json> [--output file.html] [--open]

Part of the Open Rubric Standard project by LearningTour.
"""

import argparse
import json
import sys
import webbrowser
from html import escape
from pathlib import Path


def load_rubric(path: Path) -> dict:
    """Load and validate basic structure of an ORS rubric file."""
    with open(path, encoding="utf-8") as f:
        data = json.load(f)

    if "rubric" not in data:
        print(f"Error: {path} does not contain a 'rubric' key.", file=sys.stderr)
        sys.exit(1)

    if data.get("ors_version") != "1.0":
        print(
            f"Warning: expected ors_version '1.0', got '{data.get('ors_version')}'.",
            file=sys.stderr,
        )

    return data["rubric"]


def esc(text) -> str:
    """Escape HTML, handling None gracefully."""
    if text is None:
        return ""
    return escape(str(text))


def weight_pct(w: float) -> str:
    """Format a weight as a percentage string."""
    return f"{w * 100:.0f}%"


def level_color(value: float, scale_min: float, scale_max: float) -> str:
    """Return a CSS color for a level value based on its position in the scale."""
    if scale_max == scale_min:
        return "#6B7280"
    ratio = (value - scale_min) / (scale_max - scale_min)
    if ratio <= 0.25:
        return "#DC2626"
    if ratio <= 0.5:
        return "#D97706"
    if ratio <= 0.75:
        return "#2563EB"
    return "#059669"


def level_bg(value: float, scale_min: float, scale_max: float) -> str:
    """Return a light background color for a level value."""
    if scale_max == scale_min:
        return "#F3F4F6"
    ratio = (value - scale_min) / (scale_max - scale_min)
    if ratio <= 0.25:
        return "#FEF2F2"
    if ratio <= 0.5:
        return "#FFFBEB"
    if ratio <= 0.75:
        return "#EFF6FF"
    return "#ECFDF5"


def render_rubric_html(rubric: dict) -> str:
    """Generate complete self-contained HTML for a rubric."""
    scoring = rubric.get("scoring", {})
    scale = scoring.get("scale", {"min": 1, "max": 5})
    scale_min = scale.get("min", 1)
    scale_max = scale.get("max", 5)

    author = rubric.get("author", {})
    author_parts = [esc(author.get("name", "Unknown"))]
    if author.get("org"):
        author_parts.append(f'<span class="author-org">({esc(author["org"])})</span>')

    tags_html = ""
    if rubric.get("tags"):
        pills = "".join(
            f'<span class="tag-pill">{esc(t)}</span>' for t in rubric["tags"]
        )
        tags_html = f'<div class="tags-row">{pills}</div>'

    # Scoring badges
    scoring_badges = []
    if scoring.get("method"):
        scoring_badges.append(
            f'<span class="badge badge-blue">{esc(scoring["method"])}</span>'
        )
    scoring_badges.append(
        f'<span class="badge badge-gray">{scale_min} &ndash; {scale_max}</span>'
    )
    if scoring.get("passing_score") is not None:
        scoring_badges.append(
            f'<span class="badge badge-green">Pass: {scoring["passing_score"]}</span>'
        )
    if scoring.get("aggregation"):
        scoring_badges.append(
            f'<span class="badge badge-gray">{esc(scoring["aggregation"])}</span>'
        )
    scoring_html = " ".join(scoring_badges)

    # Criteria cards
    criteria_cards = []
    for crit in rubric.get("criteria", []):
        levels_rows = []
        sorted_levels = sorted(crit.get("levels", []), key=lambda l: l["value"])
        for lvl in sorted_levels:
            color = level_color(lvl["value"], scale_min, scale_max)
            bg = level_bg(lvl["value"], scale_min, scale_max)

            indicators_html = ""
            if lvl.get("indicators"):
                items = "".join(
                    f"<li>{esc(ind)}</li>" for ind in lvl["indicators"]
                )
                indicators_html = f'<ul class="indicators">{items}</ul>'

            ai_html = ""
            if lvl.get("ai_instruction"):
                ai_html = (
                    f'<div class="ai-instruction">'
                    f'<span class="ai-label">AI:</span> {esc(lvl["ai_instruction"])}'
                    f"</div>"
                )

            levels_rows.append(
                f'<div class="level-card" style="border-left: 4px solid {color}; background: {bg};">'
                f'<div class="level-header">'
                f'<span class="level-value" style="background: {color};">{lvl["value"]}</span>'
                f'<span class="level-label">{esc(lvl["label"])}</span>'
                f"</div>"
                f'<p class="level-desc">{esc(lvl["description"])}</p>'
                f"{indicators_html}"
                f"{ai_html}"
                f"</div>"
            )

        levels_html = "\n".join(levels_rows)

        weight = crit.get("weight", 0)
        bar_width = weight * 100

        category_badge = ""
        if crit.get("category"):
            category_badge = (
                f'<span class="badge badge-purple">{esc(crit["category"])}</span>'
            )

        notes_html = ""
        if crit.get("subject_type_notes"):
            notes_items = []
            for stype, note in crit["subject_type_notes"].items():
                notes_items.append(
                    f'<div class="note-item">'
                    f'<span class="note-type">{esc(stype)}:</span> {esc(note)}'
                    f"</div>"
                )
            notes_html = (
                f'<div class="subject-notes">'
                f'<h4>Subject Type Notes</h4>'
                f'{"".join(notes_items)}'
                f"</div>"
            )

        criteria_cards.append(
            f'<div class="criterion-card">'
            f'<div class="criterion-header">'
            f'<div class="criterion-title-row">'
            f'<h3>{esc(crit["name"])}</h3>'
            f"{category_badge}"
            f"</div>"
            f'<span class="criterion-id">{esc(crit["id"])}</span>'
            f"</div>"
            f'<p class="criterion-desc">{esc(crit["description"])}</p>'
            f'<div class="weight-row">'
            f'<span class="weight-label">Weight: {weight_pct(weight)}</span>'
            f'<div class="weight-bar"><div class="weight-fill" style="width: {bar_width}%;"></div></div>'
            f"</div>"
            f'<div class="levels-grid">{levels_html}</div>'
            f"{notes_html}"
            f"</div>"
        )

    criteria_html = "\n".join(criteria_cards)

    # Evaluation config section
    eval_config_html = ""
    ec = rubric.get("evaluation_config")
    if ec:
        rows = []
        for key, label in [
            ("evaluator_type", "Primary Evaluator"),
            ("evaluator_types_supported", "Supported Evaluators"),
            ("model_hint", "Model Hint"),
            ("require_justification", "Require Justification"),
            ("confidence_threshold", "Confidence Threshold"),
            ("human_review_trigger", "Human Review Trigger"),
        ]:
            val = ec.get(key)
            if val is not None:
                if isinstance(val, list):
                    val = ", ".join(str(v) for v in val)
                elif isinstance(val, bool):
                    val = "Yes" if val else "No"
                rows.append(
                    f"<tr><td><strong>{esc(label)}</strong></td><td>{esc(str(val))}</td></tr>"
                )

        if ec.get("judge_prompt_template"):
            rows.append(
                f'<tr><td><strong>Judge Prompt Template</strong></td>'
                f'<td><code class="prompt-template">{esc(ec["judge_prompt_template"])}</code></td></tr>'
            )

        bias = ec.get("bias_mitigation")
        if bias:
            bias_parts = []
            if bias.get("position_shuffling"):
                bias_parts.append("Position Shuffling")
            if bias.get("multi_judge"):
                bias_parts.append(
                    f'Multi-Judge ({bias.get("judge_count", "?")}x, {bias.get("aggregation_method", "?")})'
                )
            if bias_parts:
                rows.append(
                    f'<tr><td><strong>Bias Mitigation</strong></td><td>{esc(", ".join(bias_parts))}</td></tr>'
                )

        eval_config_html = (
            f'<div class="section">'
            f"<h2>Evaluation Configuration</h2>"
            f'<table class="config-table">{"".join(rows)}</table>'
            f"</div>"
        )

    # Iteration config section
    iter_config_html = ""
    ic = rubric.get("iteration_config")
    if ic:
        rows = []
        for key, label in [
            ("max_iterations", "Max Iterations"),
            ("convergence_threshold", "Convergence Threshold"),
            ("feedback_format", "Feedback Format"),
            ("improvement_strategy", "Improvement Strategy"),
        ]:
            val = ic.get(key)
            if val is not None:
                rows.append(
                    f"<tr><td><strong>{esc(label)}</strong></td><td>{esc(str(val))}</td></tr>"
                )
        iter_config_html = (
            f'<div class="section">'
            f"<h2>Iteration Configuration</h2>"
            f'<table class="config-table">{"".join(rows)}</table>'
            f"</div>"
        )

    # Meta info row
    meta_items = []
    if rubric.get("domain"):
        meta_items.append(f'<span class="meta-item"><strong>Domain:</strong> {esc(rubric["domain"])}</span>')
    if rubric.get("subject_type"):
        meta_items.append(f'<span class="meta-item"><strong>Subject:</strong> {esc(rubric["subject_type"])}</span>')
    if rubric.get("version"):
        meta_items.append(f'<span class="meta-item"><strong>Version:</strong> {esc(rubric["version"])}</span>')
    if rubric.get("language"):
        meta_items.append(f'<span class="meta-item"><strong>Language:</strong> {esc(rubric["language"])}</span>')
    if rubric.get("license"):
        meta_items.append(f'<span class="meta-item"><strong>License:</strong> {esc(rubric["license"])}</span>')
    meta_row = " ".join(meta_items)

    html = f"""<!DOCTYPE html>
<html lang="{esc(rubric.get('language', 'en'))}">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{esc(rubric["name"])} — ORS Rubric</title>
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
    background: linear-gradient(135deg, #1E40AF, #2563EB);
    color: white;
    padding: 40px 32px;
    border-radius: 12px;
    margin-bottom: 24px;
}}
.header h1 {{
    margin: 0 0 8px 0;
    font-size: 28px;
    font-weight: 700;
    letter-spacing: -0.5px;
}}
.header .description {{
    margin: 0 0 16px 0;
    opacity: 0.92;
    font-size: 16px;
    line-height: 1.5;
}}
.header .author {{
    font-size: 14px;
    opacity: 0.85;
}}
.author-org {{ opacity: 0.75; }}
.meta-row {{
    display: flex;
    flex-wrap: wrap;
    gap: 16px;
    margin-top: 16px;
    padding-top: 16px;
    border-top: 1px solid rgba(255,255,255,0.25);
    font-size: 14px;
}}
.meta-item {{ opacity: 0.9; }}
.meta-item strong {{ opacity: 0.75; font-weight: 500; }}
.scoring-row {{
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 8px;
    margin-bottom: 24px;
    padding: 16px;
    background: white;
    border-radius: 8px;
    box-shadow: 0 1px 3px rgba(0,0,0,0.08);
}}
.scoring-row .label {{
    font-weight: 600;
    color: #475569;
    margin-right: 4px;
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
.badge-purple {{ background: #EDE9FE; color: #5B21B6; }}
.badge-orange {{ background: #FEF3C7; color: #92400E; }}
.badge-red {{ background: #FEE2E2; color: #991B1B; }}
.tags-row {{
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    margin-top: 12px;
}}
.tag-pill {{
    display: inline-block;
    padding: 2px 10px;
    border-radius: 12px;
    font-size: 12px;
    font-weight: 500;
    background: rgba(255,255,255,0.2);
    color: white;
    border: 1px solid rgba(255,255,255,0.3);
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
.criterion-card {{
    background: white;
    border-radius: 10px;
    padding: 24px;
    margin-bottom: 20px;
    box-shadow: 0 1px 3px rgba(0,0,0,0.08);
    border: 1px solid #E2E8F0;
}}
.criterion-header {{
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    margin-bottom: 8px;
    gap: 12px;
}}
.criterion-title-row {{
    display: flex;
    align-items: center;
    gap: 10px;
    flex-wrap: wrap;
}}
.criterion-header h3 {{
    margin: 0;
    font-size: 18px;
    font-weight: 700;
    color: #1E293B;
}}
.criterion-id {{
    font-family: 'SF Mono', Monaco, 'Cascadia Code', monospace;
    font-size: 12px;
    color: #94A3B8;
    background: #F8FAFC;
    padding: 2px 8px;
    border-radius: 4px;
    white-space: nowrap;
}}
.criterion-desc {{
    color: #475569;
    margin: 0 0 16px 0;
    font-size: 15px;
}}
.weight-row {{
    display: flex;
    align-items: center;
    gap: 12px;
    margin-bottom: 16px;
}}
.weight-label {{
    font-size: 13px;
    font-weight: 600;
    color: #64748B;
    min-width: 90px;
}}
.weight-bar {{
    flex: 1;
    height: 8px;
    background: #E2E8F0;
    border-radius: 4px;
    overflow: hidden;
}}
.weight-fill {{
    height: 100%;
    background: linear-gradient(90deg, #2563EB, #3B82F6);
    border-radius: 4px;
    transition: width 0.3s;
}}
.levels-grid {{
    display: flex;
    flex-direction: column;
    gap: 10px;
}}
.level-card {{
    padding: 14px 16px;
    border-radius: 8px;
}}
.level-header {{
    display: flex;
    align-items: center;
    gap: 10px;
    margin-bottom: 6px;
}}
.level-value {{
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 30px;
    height: 30px;
    border-radius: 50%;
    color: white;
    font-weight: 700;
    font-size: 14px;
    flex-shrink: 0;
}}
.level-label {{
    font-weight: 700;
    font-size: 15px;
    color: #1E293B;
}}
.level-desc {{
    margin: 0 0 6px 0;
    font-size: 14px;
    color: #475569;
}}
.indicators {{
    margin: 6px 0;
    padding-left: 20px;
    font-size: 13px;
    color: #64748B;
}}
.indicators li {{
    margin-bottom: 2px;
}}
.ai-instruction {{
    margin-top: 6px;
    padding: 8px 10px;
    background: rgba(0,0,0,0.04);
    border-radius: 6px;
    font-size: 13px;
    color: #64748B;
    font-style: italic;
}}
.ai-label {{
    font-weight: 700;
    color: #7C3AED;
    font-style: normal;
}}
.subject-notes {{
    margin-top: 14px;
    padding: 12px 14px;
    background: #F8FAFC;
    border-radius: 8px;
    border: 1px solid #E2E8F0;
}}
.subject-notes h4 {{
    margin: 0 0 8px 0;
    font-size: 13px;
    font-weight: 700;
    color: #64748B;
    text-transform: uppercase;
    letter-spacing: 0.5px;
}}
.note-item {{
    font-size: 14px;
    color: #475569;
    margin-bottom: 4px;
}}
.note-type {{
    font-weight: 600;
    color: #1E293B;
}}
.config-table {{
    width: 100%;
    border-collapse: collapse;
    background: white;
    border-radius: 8px;
    overflow: hidden;
    box-shadow: 0 1px 3px rgba(0,0,0,0.08);
    border: 1px solid #E2E8F0;
}}
.config-table td {{
    padding: 10px 16px;
    font-size: 14px;
    border-bottom: 1px solid #F1F5F9;
    vertical-align: top;
}}
.config-table tr:last-child td {{
    border-bottom: none;
}}
.config-table td:first-child {{
    width: 200px;
    color: #475569;
    background: #F8FAFC;
}}
.prompt-template {{
    font-size: 12px;
    word-break: break-word;
    color: #475569;
    background: #F1F5F9;
    padding: 2px 6px;
    border-radius: 4px;
}}
.footer {{
    text-align: center;
    padding: 24px;
    font-size: 13px;
    color: #94A3B8;
    border-top: 1px solid #E2E8F0;
    margin-top: 40px;
}}
.footer a {{ color: #2563EB; text-decoration: none; }}
.footer a:hover {{ text-decoration: underline; }}

@media (max-width: 640px) {{
    .container {{ padding: 12px 8px; }}
    .header {{ padding: 24px 16px; }}
    .header h1 {{ font-size: 22px; }}
    .criterion-card {{ padding: 16px; }}
    .criterion-header {{ flex-direction: column; }}
    .meta-row {{ gap: 8px; }}
    .config-table td:first-child {{ width: 140px; }}
}}

@media print {{
    body {{ background: white; }}
    .container {{ max-width: 100%; padding: 0; }}
    .header {{ background: #1E40AF; -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
    .criterion-card {{ break-inside: avoid; page-break-inside: avoid; }}
    .level-card {{ break-inside: avoid; page-break-inside: avoid; }}
    .level-value {{ -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
    .badge {{ -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
    .tag-pill {{ -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
    .weight-fill {{ -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
}}
</style>
</head>
<body>
<div class="container">

<div class="header">
    <h1>{esc(rubric["name"])}</h1>
    <p class="description">{esc(rubric["description"])}</p>
    <div class="author">By {" ".join(author_parts)}</div>
    {tags_html}
    <div class="meta-row">{meta_row}</div>
</div>

<div class="scoring-row">
    <span class="label">Scoring:</span>
    {scoring_html}
</div>

<div class="section">
    <h2>Criteria ({len(rubric.get("criteria", []))})</h2>
    {criteria_html}
</div>

{eval_config_html}
{iter_config_html}

<div class="footer">
    Generated by <a href="https://github.com/LearningTour/open-rubric-standard">ORS Visualizer</a> &mdash;
    Open Rubric Standard v{esc(rubric.get("version", "?"))}
</div>

</div>
</body>
</html>"""
    return html


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate an HTML visualization of an ORS rubric file."
    )
    parser.add_argument(
        "rubric",
        type=Path,
        help="Path to an ORS rubric JSON file (.ors.json)",
    )
    parser.add_argument(
        "--output", "-o",
        type=Path,
        default=None,
        help="Output HTML file path (default: <rubric-stem>.html)",
    )
    parser.add_argument(
        "--open",
        action="store_true",
        dest="open_browser",
        help="Open the generated HTML in the default browser",
    )
    args = parser.parse_args()

    rubric_path = args.rubric.resolve()
    if not rubric_path.exists():
        print(f"Error: file not found: {rubric_path}", file=sys.stderr)
        sys.exit(1)

    rubric = load_rubric(rubric_path)

    if args.output:
        output_path = args.output.resolve()
    else:
        stem = rubric_path.stem
        if stem.endswith(".ors"):
            stem = stem[:-4]
        output_path = rubric_path.parent / f"{stem}.html"

    html = render_rubric_html(rubric)
    output_path.write_text(html, encoding="utf-8")
    print(f"Rubric visualization written to: {output_path}")

    if args.open_browser:
        webbrowser.open(output_path.as_uri())


if __name__ == "__main__":
    main()
