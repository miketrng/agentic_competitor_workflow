# Competitor Analysis & Research

## Objective
Produce a branded PDF report that identifies the user's real competitors, researches what they're doing well and where they're weak, and surfaces concrete opportunities for the user's own business — so they have a repeatable way to keep tabs on their market.

## When to run
On-demand, whenever the user asks for a fresh competitor analysis (e.g. "run my competitor analysis", "what's changed with my competitors"). There is no schedule — each run does live research, so results reflect the current state of the market.

## Phase 1 — Onboarding (one-time, re-run only when info changes)

Skip this phase entirely if `data/business_profile.json` and `assets/brand/brand_config.json` already exist and the user hasn't said their business or brand has changed. Otherwise:

### 1a. Business profile
Ask the user for (don't over-ask — fill in gaps sensibly if they give a natural-language description instead of field-by-field answers):
- `name` — business name
- `industry` — industry/niche
- `offering` — what they sell/do
- `target_customer` — who they serve
- `usp` — their differentiator
- `pricing_model` — how they charge
- `market` — geography or market segment
- `known_competitors` — any competitors they already know of (list, can be empty)

Save as `data/business_profile.json` (schema below). This directory is NOT disposable — it persists across runs.

### 1b. Brand kit
Ask the user for their logo file and brand guidelines (a doc, or just hex codes/font names described directly), plus font files (.ttf/.otf) if they have their exact brand typeface.

- Copy the logo into `assets/brand/logo.<ext>`.
- Copy any font files into `assets/brand/fonts/`.
- Read the guidelines doc (the Read tool handles PDFs directly) and extract: primary/secondary/accent colors (as hex), heading font family, body font family. This is a judgment call, not something to script — read the doc and use your own interpretation of what the primary/secondary/accent colors are.
- Write `assets/brand/brand_config.json` (schema below), with `logo_path` and font `file` paths relative to the repo root.
- If no font files were provided, set `fonts.heading.file` / `fonts.body.file` to `null` — the PDF tool falls back to a standard sans-serif in that case. Same for `logo_path`.

## Phase 2 — Per-run research & report

1. Load `data/business_profile.json`. If missing, run Phase 1 first.
2. Load `assets/brand/brand_config.json`. If missing, run Phase 1b first.
3. **Discover competitors**: use `WebSearch` to find 3-5 real, currently-active competitors based on the business profile's industry, offering, and market. Prioritize any names in `known_competitors`, but validate they're still relevant and look for ones the user hasn't named.
4. **Research each competitor**: use `WebSearch`/`WebFetch` against their site (homepage, pricing/product pages, about page) and review/sentiment sources (G2, Trustpilot, Reddit, recent news/press) to gather: positioning, pricing, strengths, weaknesses/complaints, recent moves. Keep a running note of source URLs used per competitor.
5. **Synthesize**: compare findings against the business profile. Produce:
   - An executive summary (3-5 sentences, the headline findings)
   - Opportunities: concrete, specific gaps/differentiation angles for the user's business (not generic advice — tie each one to a specific competitor finding)
   - Market monitoring recommendations: what to track going forward and a suggested check-in cadence
6. Write the synthesis to `.tmp/competitor_research/report_content.json` per the schema below. This file is disposable — regenerated every run.
7. Generate the PDF:
   ```
   python tools/generate_brand_pdf.py \
     --content .tmp/competitor_research/report_content.json \
     --brand assets/brand/brand_config.json \
     --out "reports/<company-slug>_competitor_analysis_<YYYY-MM-DD>.pdf"
   ```
   (Activate the repo's `.venv` first: `source .venv/bin/activate`.)
8. Tell the user the output path. Offer to walk through the highlights.

## Edge cases
- **Business profile missing** → run Phase 1a before continuing.
- **Brand kit missing** → run Phase 1b before continuing; if the user has no logo/brand assets at all, generate the PDF anyway with `logo_path: null` and reasonable default colors/fonts, and tell the user it's unbranded.
- **Fewer than 3 competitors found** → proceed with what was found rather than inventing competitors; note the gap in the executive summary.
- **Low-confidence or stale data on a competitor** (e.g. sparse web presence) → say so in that competitor's section rather than guessing.
- **User wants a broader sweep** (more than 3-5 competitors) → fine to expand on request; the report template supports any number of competitor entries.

## Data schemas

`data/business_profile.json`:
```json
{
  "name": "Acme Coffee Co.",
  "industry": "Specialty coffee roaster & cafe",
  "offering": "Single-origin roasted beans, cafe drinks, wholesale",
  "target_customer": "Urban professionals, 25-45, coffee enthusiasts",
  "usp": "Direct-trade sourcing with farmer profit-sharing",
  "pricing_model": "Premium retail + subscription",
  "market": "Seattle metro area",
  "known_competitors": ["Stumptown", "Blue Bottle"]
}
```

`assets/brand/brand_config.json`:
```json
{
  "company_name": "Acme Coffee Co.",
  "logo_path": "assets/brand/logo.png",
  "colors": {
    "primary": "#3b2a1a",
    "secondary": "#8a6d4b",
    "accent": "#d98324",
    "text": "#2b2b2b",
    "background": "#ffffff"
  },
  "fonts": {
    "heading": {"family": "Brand Heading Font", "file": "assets/brand/fonts/Heading-Bold.ttf"},
    "body": {"family": "Brand Body Font", "file": "assets/brand/fonts/Body-Regular.ttf"}
  }
}
```

`.tmp/competitor_research/report_content.json`:
```json
{
  "company_name": "Acme Coffee Co.",
  "report_date": "2026-08-26",
  "executive_summary": "...",
  "business_snapshot": { "...copied/summarized from business_profile.json..." },
  "competitors": [
    {
      "name": "Stumptown Coffee Roasters",
      "url": "stumptowncoffee.com",
      "positioning": "...",
      "pricing": "...",
      "strengths": ["...", "..."],
      "weaknesses": ["...", "..."],
      "recent_moves": "...",
      "sources": ["https://...", "https://..."]
    }
  ],
  "opportunities": [
    {"title": "...", "description": "..."}
  ],
  "market_monitoring": {
    "suggested_cadence": "Quarterly",
    "recommendations": ["...", "..."]
  }
}
```

## Tools used
- `tools/generate_brand_pdf.py` — renders `report_content.json` + `brand_config.json` into the final branded PDF via Jinja2 + WeasyPrint. See its docstring for CLI usage.
- Built-in `WebSearch` / `WebFetch` — used directly for competitor discovery and research; no custom scraping tool needed for this workflow.

## Learnings / setup notes
- WeasyPrint requires the `pango` and `glib` system libraries (installed via `brew install pango`, which pulls in glib as a dependency). On Apple Silicon Macs, WeasyPrint's cffi bindings can't find Homebrew-installed libs by bare name unless `DYLD_FALLBACK_LIBRARY_PATH` includes `/opt/homebrew/lib` — `tools/generate_brand_pdf.py` sets this automatically before importing WeasyPrint, so no manual env setup is needed to run it.
- Python deps live in the repo's `.venv` (`requirements.txt`: `weasyprint`, `jinja2`). Activate with `source .venv/bin/activate` before running the tool.
