#!/usr/bin/env python3
"""
Renders a competitor-analysis report to a branded PDF.

Usage:
    python tools/generate_brand_pdf.py \
        --content .tmp/competitor_research/report_content.json \
        --brand assets/brand/brand_config.json \
        --out reports/acme_competitor_analysis_2026-08-26.pdf

Inputs are two JSON files (see workflows/competitor_analysis.md for schemas):
  --content   report content: business snapshot, competitors, opportunities, etc.
  --brand     brand config: logo path, colors, fonts (all paths relative to repo root)
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

# WeasyPrint's cffi bindings look up Homebrew-installed libs (pango/glib) by bare
# name, which macOS's dyld will not find unless this fallback path is set --
# must happen before `weasyprint` is imported.
os.environ.setdefault("DYLD_FALLBACK_LIBRARY_PATH", "/opt/homebrew/lib:/usr/local/lib")

from jinja2 import Environment, BaseLoader  # noqa: E402
from weasyprint import HTML  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent

TEMPLATE = """
<html>
<head>
<style>
  {% if heading_font_file %}
  @font-face {
    font-family: "BrandHeading";
    src: url("file://{{ heading_font_file }}");
  }
  {% endif %}
  {% if body_font_file %}
  @font-face {
    font-family: "BrandBody";
    src: url("file://{{ body_font_file }}");
  }
  {% endif %}

  @page {
    size: Letter;
    margin: 2.2cm 2cm 2.5cm 2cm;
    @bottom-center {
      content: "{{ company_name }} \\2014 Competitor Analysis \\2014 Page " counter(page) " of " counter(pages);
      font-family: {{ body_font_stack }};
      font-size: 8pt;
      color: {{ colors.text }};
    }
  }

  body {
    font-family: {{ body_font_stack }};
    color: {{ colors.text }};
    background: {{ colors.background }};
    font-size: 10.5pt;
    line-height: 1.5;
  }
  h1, h2, h3 {
    font-family: {{ heading_font_stack }};
    color: {{ colors.primary }};
  }
  h1 { font-size: 24pt; margin-bottom: 0.2em; }
  h2 {
    font-size: 15pt;
    border-bottom: 2px solid {{ colors.primary }};
    padding-bottom: 4px;
    margin-top: 1.4em;
  }
  h3 { font-size: 12pt; color: {{ colors.secondary }}; margin-bottom: 0.2em; }

  .cover {
    page-break-after: always;
    text-align: center;
    padding-top: 30%;
  }
  .cover img.logo { max-width: 220px; max-height: 140px; margin-bottom: 2em; }
  .cover h1 { font-size: 30pt; }
  .cover .subtitle { font-size: 13pt; color: {{ colors.secondary }}; margin-top: 0.5em; }
  .cover .date { font-size: 10pt; color: {{ colors.text }}; margin-top: 2em; }

  .accent-box {
    background: {{ colors.accent }}22;
    border-left: 4px solid {{ colors.accent }};
    padding: 10px 14px;
    margin: 10px 0;
  }
  .competitor {
    border: 1px solid {{ colors.secondary }}55;
    border-radius: 6px;
    padding: 12px 16px;
    margin-bottom: 14px;
    page-break-inside: avoid;
  }
  .competitor .meta { color: {{ colors.secondary }}; font-size: 9.5pt; margin-bottom: 6px; }
  .field-label { font-weight: bold; color: {{ colors.primary }}; }
  ul { margin-top: 4px; }
  .opportunity {
    margin-bottom: 12px;
    page-break-inside: avoid;
  }
  .sources { font-size: 8.5pt; color: {{ colors.secondary }}; }
  table.snapshot { width: 100%; border-collapse: collapse; margin-top: 8px; }
  table.snapshot td { padding: 4px 8px; vertical-align: top; border-bottom: 1px solid {{ colors.secondary }}33; }
  table.snapshot td.label { font-weight: bold; color: {{ colors.primary }}; width: 32%; }
</style>
</head>
<body>

<div class="cover">
  {% if logo_file %}<img class="logo" src="file://{{ logo_file }}">{% endif %}
  <h1>Competitor Analysis</h1>
  <div class="subtitle">{{ company_name }}</div>
  <div class="date">{{ report_date }}</div>
</div>

<h2>Executive Summary</h2>
<div class="accent-box">{{ executive_summary }}</div>

<h2>Business Snapshot</h2>
<table class="snapshot">
  {% for key, value in business_snapshot.items() %}
  <tr>
    <td class="label">{{ key.replace('_', ' ').title() }}</td>
    <td>{{ value if value is string else (value | join(', ') if value else '—') }}</td>
  </tr>
  {% endfor %}
</table>

<h2>Competitor Landscape</h2>
<ul>
  {% for c in competitors %}
  <li><span class="field-label">{{ c.name }}</span>{% if c.url %} &mdash; {{ c.url }}{% endif %}</li>
  {% endfor %}
</ul>

<h2>Competitor Deep-Dives</h2>
{% for c in competitors %}
<div class="competitor">
  <h3>{{ c.name }}</h3>
  <div class="meta">{{ c.url }}</div>
  <div><span class="field-label">Positioning:</span> {{ c.positioning }}</div>
  <div><span class="field-label">Pricing:</span> {{ c.pricing }}</div>
  <div><span class="field-label">Strengths:</span>
    <ul>{% for s in c.strengths %}<li>{{ s }}</li>{% endfor %}</ul>
  </div>
  <div><span class="field-label">Weaknesses:</span>
    <ul>{% for w in c.weaknesses %}<li>{{ w }}</li>{% endfor %}</ul>
  </div>
  {% if c.recent_moves %}
  <div><span class="field-label">Recent moves:</span> {{ c.recent_moves }}</div>
  {% endif %}
  {% if c.sources %}
  <div class="sources">Sources: {{ c.sources | join(' • ') }}</div>
  {% endif %}
</div>
{% endfor %}

<h2>Opportunities for Improvement</h2>
{% for o in opportunities %}
<div class="opportunity">
  <h3>{{ o.title }}</h3>
  <div>{{ o.description }}</div>
</div>
{% endfor %}

<h2>Market Monitoring Recommendations</h2>
<div><span class="field-label">Suggested cadence:</span> {{ market_monitoring.suggested_cadence }}</div>
<ul>
  {% for r in market_monitoring.recommendations %}
  <li>{{ r }}</li>
  {% endfor %}
</ul>

</body>
</html>
"""


def load_json(path: Path) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def resolve_path(raw: str | None) -> str | None:
    """Resolve a path from a JSON config (relative to repo root) to an absolute path."""
    if not raw:
        return None
    p = Path(raw)
    if not p.is_absolute():
        p = REPO_ROOT / p
    return str(p.resolve())


def font_stack(css_family: str, file_provided: bool, family_name: str | None) -> str:
    """Build a CSS font-family stack: the @font-face name if a file was embedded,
    else the brand's named system font (e.g. "Avenir Next"), else generic sans-serif."""
    parts = []
    if file_provided:
        parts.append(f'"{css_family}"')
    if family_name:
        parts.append(f'"{family_name}"')
    parts.append("sans-serif")
    return ", ".join(parts)


def build_html(content: dict, brand: dict) -> str:
    env = Environment(loader=BaseLoader())
    template = env.from_string(TEMPLATE)

    colors = brand.get("colors", {})
    fonts = brand.get("fonts", {})
    heading_font_file = resolve_path(fonts.get("heading", {}).get("file"))
    body_font_file = resolve_path(fonts.get("body", {}).get("file"))

    return template.render(
        company_name=content.get("company_name", brand.get("company_name", "")),
        report_date=content.get("report_date", ""),
        executive_summary=content.get("executive_summary", ""),
        business_snapshot=content.get("business_snapshot", {}),
        competitors=content.get("competitors", []),
        opportunities=content.get("opportunities", []),
        market_monitoring=content.get(
            "market_monitoring", {"recommendations": [], "suggested_cadence": ""}
        ),
        logo_file=resolve_path(brand.get("logo_path")),
        heading_font_file=heading_font_file,
        body_font_file=body_font_file,
        heading_font_stack=font_stack("BrandHeading", bool(heading_font_file), fonts.get("heading", {}).get("family")),
        body_font_stack=font_stack("BrandBody", bool(body_font_file), fonts.get("body", {}).get("family")),
        colors={
            "primary": colors.get("primary", "#111111"),
            "secondary": colors.get("secondary", "#555555"),
            "accent": colors.get("accent", "#2266ee"),
            "text": colors.get("text", "#111111"),
            "background": colors.get("background", "#ffffff"),
        },
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--content", required=True, help="Path to report content JSON")
    parser.add_argument("--brand", required=True, help="Path to brand config JSON")
    parser.add_argument("--out", required=True, help="Output PDF path")
    args = parser.parse_args()

    content = load_json(Path(args.content))
    brand = load_json(Path(args.brand))

    html_str = build_html(content, brand)

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    HTML(string=html_str, base_url=str(REPO_ROOT)).write_pdf(str(out_path))
    print(f"Wrote {out_path}")


if __name__ == "__main__":
    sys.exit(main())
