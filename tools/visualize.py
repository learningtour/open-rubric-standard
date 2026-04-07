#!/usr/bin/env python3
"""
ORS Rubric Visualizer — generates a self-contained HTML rubric table
in the classic format: criteria as rows, levels as columns.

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


def collect_level_values(rubric: dict) -> list[float]:
    """Collect all unique level values across criteria, sorted ascending."""
    values = set()
    for crit in rubric.get("criteria", []):
        for lvl in crit.get("levels", []):
            values.add(lvl["value"])
    return sorted(values)


def column_color(index: int, total: int) -> tuple[str, str, str]:
    """Return (header_bg, header_text, cell_bg) for a column by position.

    Gradient: red/dark → orange → yellow-green → green
    Matching the classic rubric style from the reference image.
    """
    colors = [
        ("#C0392B", "#FFFFFF", "#FADBD8"),  # red
        ("#D4AC0D", "#FFFFFF", "#FEF9E7"),  # dark yellow / olive
        ("#27AE60", "#FFFFFF", "#EAFAF1"),  # green
        ("#2980B9", "#FFFFFF", "#EBF5FB"),  # blue (for 5+ levels)
        ("#8E44AD", "#FFFFFF", "#F4ECF7"),  # purple
    ]

    if total <= 1:
        return colors[2]

    # Map common level counts to distinct color schemes
    if total == 2:
        scheme = [colors[0], colors[2]]
    elif total == 3:
        scheme = [colors[0], colors[1], colors[2]]
    elif total == 4:
        scheme = [
            ("#C0392B", "#FFFFFF", "#FADBD8"),
            ("#D4AC0D", "#FFFFFF", "#FEF9E7"),
            ("#27AE60", "#FFFFFF", "#EAFAF1"),
            ("#00B4D8", "#FFFFFF", "#E0F7FA"),
        ]
    elif total == 5:
        scheme = [
            ("#C0392B", "#FFFFFF", "#FADBD8"),
            ("#E67E22", "#FFFFFF", "#FDF2E9"),
            ("#D4AC0D", "#FFFFFF", "#FEF9E7"),
            ("#27AE60", "#FFFFFF", "#EAFAF1"),
            ("#00B4D8", "#FFFFFF", "#E0F7FA"),
        ]
    else:
        # For 6+ levels, interpolate
        scheme = []
        for i in range(total):
            scheme.append(colors[i % len(colors)])

    return scheme[min(index, len(scheme) - 1)]


def render_rubric_html(rubric: dict) -> str:
    """Generate complete self-contained HTML rubric table."""
    scoring = rubric.get("scoring", {})
    scale = scoring.get("scale", {"min": 1, "max": 5})
    author = rubric.get("author", {})
    author_str = esc(author.get("name", ""))
    if author.get("org"):
        author_str += f" ({esc(author['org'])})"

    # Determine the unified level columns from all criteria
    level_values = collect_level_values(rubric)
    num_levels = len(level_values)

    # Build level labels from first criterion that has each value
    level_labels: dict[float, str] = {}
    for val in level_values:
        for crit in rubric.get("criteria", []):
            for lvl in crit.get("levels", []):
                if lvl["value"] == val and val not in level_labels:
                    level_labels[val] = lvl.get("label", str(val))

    # Build column headers
    col_headers = []
    for i, val in enumerate(level_values):
        hdr_bg, hdr_text, _ = column_color(i, num_levels)
        label = level_labels.get(val, str(val))
        col_headers.append(
            f'<th style="background:{hdr_bg}; color:{hdr_text};">'
            f'{esc(label)}<span class="level-num">{val}</span></th>'
        )

    # Build rows per criterion
    rows_html = []
    for crit in rubric.get("criteria", []):
        # Map this criterion's levels by value
        crit_levels: dict[float, dict] = {}
        for lvl in crit.get("levels", []):
            crit_levels[lvl["value"]] = lvl

        weight_pct = f"{crit.get('weight', 0) * 100:.0f}%"

        # Criterion header cell
        crit_cell = (
            f'<td class="crit-cell">'
            f'<div class="crit-name">{esc(crit["name"])}</div>'
            f'<div class="crit-weight">{weight_pct}</div>'
            f'</td>'
        )

        # Level cells
        level_cells = []
        for i, val in enumerate(level_values):
            _, _, cell_bg = column_color(i, num_levels)
            lvl = crit_levels.get(val)
            if lvl:
                desc = esc(lvl.get("description", ""))

                # Indicators as small list
                indicators = ""
                if lvl.get("indicators"):
                    items = "".join(f"<li>{esc(ind)}</li>" for ind in lvl["indicators"])
                    indicators = f'<ul class="indicators">{items}</ul>'

                level_cells.append(
                    f'<td class="level-cell" style="background:{cell_bg};">'
                    f'<div class="level-desc">{desc}</div>'
                    f'{indicators}'
                    f'</td>'
                )
            else:
                level_cells.append(
                    f'<td class="level-cell empty" style="background:{cell_bg};">—</td>'
                )

        rows_html.append(f'<tr>{crit_cell}{"".join(level_cells)}</tr>')

    # Meta info
    meta_parts = []
    if rubric.get("domain"):
        meta_parts.append(f"<strong>Domein:</strong> {esc(rubric['domain'])}")
    if rubric.get("subject_type"):
        meta_parts.append(f"<strong>Subject:</strong> {esc(rubric['subject_type'])}")
    if scoring.get("method"):
        meta_parts.append(f"<strong>Scoring:</strong> {esc(scoring['method'])}")
    meta_parts.append(f"<strong>Schaal:</strong> {scale.get('min', 1)} – {scale.get('max', 5)}")
    if scoring.get("passing_score") is not None:
        meta_parts.append(f"<strong>Voldoende:</strong> {scoring['passing_score']}")
    if rubric.get("language"):
        meta_parts.append(f"<strong>Taal:</strong> {esc(rubric['language'])}")
    if rubric.get("version"):
        meta_parts.append(f"<strong>Versie:</strong> {esc(rubric['version'])}")
    meta_html = " &nbsp;|&nbsp; ".join(meta_parts)

    # Tags
    tags_html = ""
    if rubric.get("tags"):
        pills = " ".join(f'<span class="tag">{esc(t)}</span>' for t in rubric["tags"])
        tags_html = f'<div class="tags">{pills}</div>'

    # Column width calculation
    crit_width = "18%"
    level_width = f"{82 / max(num_levels, 1):.1f}%"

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
    background: #FFFFFF;
    color: #2C3E50;
    margin: 0;
    padding: 20px;
    line-height: 1.5;
    font-size: 14px;
}}
.page {{
    max-width: 1200px;
    margin: 0 auto;
}}
h1 {{
    font-size: 24px;
    font-weight: 700;
    color: #1a1a1a;
    margin: 0 0 4px 0;
    text-transform: uppercase;
    letter-spacing: 0.5px;
}}
.subtitle {{
    color: #555;
    font-size: 15px;
    margin: 0 0 12px 0;
}}
.author {{
    color: #777;
    font-size: 13px;
    margin-bottom: 8px;
}}
.meta {{
    font-size: 12px;
    color: #666;
    margin-bottom: 8px;
    line-height: 1.8;
}}
.meta strong {{
    color: #444;
}}
.tags {{
    margin-bottom: 16px;
}}
.tag {{
    display: inline-block;
    background: #E8F4FD;
    color: #2980B9;
    padding: 2px 10px;
    border-radius: 12px;
    font-size: 11px;
    font-weight: 600;
    margin-right: 4px;
}}

/* Rubric Table */
.rubric-table {{
    width: 100%;
    border-collapse: collapse;
    margin-top: 8px;
    border: 2px solid #BDC3C7;
    table-layout: fixed;
}}
.rubric-table th {{
    padding: 14px 12px;
    font-size: 15px;
    font-weight: 700;
    text-align: center;
    border: 1px solid #BDC3C7;
    position: relative;
}}
.rubric-table th .level-num {{
    display: block;
    font-size: 11px;
    font-weight: 400;
    opacity: 0.85;
    margin-top: 2px;
}}
.rubric-table th.crit-header {{
    background: #ECF0F1;
    color: #2C3E50;
    text-align: left;
    font-size: 14px;
    width: {crit_width};
}}
.rubric-table td {{
    border: 1px solid #D5D8DC;
    vertical-align: top;
}}
.crit-cell {{
    padding: 14px 12px;
    background: #F8F9FA;
    width: {crit_width};
}}
.crit-name {{
    font-weight: 700;
    font-size: 14px;
    color: #2C3E50;
    margin-bottom: 4px;
}}
.crit-weight {{
    font-size: 11px;
    color: #888;
    font-weight: 600;
}}
.level-cell {{
    padding: 12px;
    font-size: 13px;
    color: #333;
    line-height: 1.55;
    width: {level_width};
}}
.level-cell.empty {{
    text-align: center;
    color: #CCC;
    font-size: 18px;
}}
.level-desc {{
    margin: 0;
}}
.indicators {{
    margin: 8px 0 0 0;
    padding-left: 16px;
    font-size: 11px;
    color: #777;
}}
.indicators li {{
    margin-bottom: 2px;
}}
.footer {{
    text-align: center;
    padding: 16px;
    font-size: 11px;
    color: #AAA;
    margin-top: 24px;
}}
.footer a {{ color: #2980B9; text-decoration: none; }}

@media print {{
    body {{ padding: 0; font-size: 11px; }}
    .rubric-table th, .rubric-table td {{
        -webkit-print-color-adjust: exact;
        print-color-adjust: exact;
        padding: 8px 6px;
    }}
    .rubric-table {{ font-size: 11px; }}
    tr {{ page-break-inside: avoid; }}
}}
@media (max-width: 768px) {{
    body {{ padding: 8px; font-size: 12px; }}
    .rubric-table {{ font-size: 11px; }}
    .rubric-table th {{ padding: 8px 6px; font-size: 12px; }}
    .level-cell {{ padding: 8px 6px; font-size: 11px; }}
    .crit-cell {{ padding: 8px 6px; }}
}}
</style>
</head>
<body>
<div class="page">

<h1>{esc(rubric["name"])}</h1>
<p class="subtitle">{esc(rubric.get("description", ""))}</p>
<div class="author">{author_str}</div>
<div class="meta">{meta_html}</div>
{tags_html}

<table class="rubric-table">
<thead>
<tr>
    <th class="crit-header">Categorie</th>
    {"".join(col_headers)}
</tr>
</thead>
<tbody>
{"".join(rows_html)}
</tbody>
</table>

<div class="footer">
    Open Rubric Standard v{esc(rubric.get("version", "?"))} &mdash;
    <a href="https://github.com/learningtour/open-rubric-standard">github.com/learningtour/open-rubric-standard</a>
</div>

</div>
</body>
</html>"""
    return html


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate an HTML rubric table from an ORS rubric file."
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
