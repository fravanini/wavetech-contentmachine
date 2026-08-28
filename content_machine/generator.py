"""Content generator — uses Claude to produce structured slide copy for each post type."""

import json
import anthropic
from config.settings import ANTHROPIC_API_KEY

client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

BRAND_CONTEXT = """
You are the content strategist for WaveTech Trading, a company selling systematic XAUUSD
(gold) algorithmic trading strategies on the MQL5 Market.

Brand voice: technical-premium, confident, data-driven, direct. No hype, no exaggerated
promises. Transparency is the brand's core differentiator — full backtest data, Monte Carlo
stress tests, no martingale, no grid, no averaging down.

Target audience: quantitative traders, EA buyers, algo-traders looking for systematic strategies.

Strategy portfolio:
- Wave 1 (green #00FFB3): Breaker, Crest, Swell, Riptide, Current
- Wave 2 (cyan #00D4FF): Tide, Horizon, Drift, Surge, Ripple
- Wave 3 (violet #B980FF): Eddy, Reef, Channel, Tsunami, Gust

Key differentiators:
- Full dataset open (not just highlight reel)
- Portfolio builder with correlation matrix
- Monte Carlo stress test live in browser
- < 0.5% of candidates survive the filter

Always write in {{ language }}.

INSTAGRAM COPY RULES — follow strictly:
- Body text: max 2 sentences, max 25 words total. One idea only.
- Bullet points: max 3 items, each item max 7 words. Short and punchy.
- No filler words. Every word must earn its space.
- Numbers use DM Mono style (no decoration, just the number).
"""


def generate_resultado(data: dict, language: str = "pt") -> list[dict]:
    """
    data keys: strategy_name, wave_label, period, net_profit, profit_factor,
               sharpe, max_dd, win_rate, total_trades, equity_values (list[float]),
               analysis_text (optional), performance_context (optional)
    Returns list of 6 slide context dicts.
    """
    prompt = f"""
{BRAND_CONTEXT.replace('{{ language }}', language)}

Generate carousel copy for a RESULTADO (performance result) post.

Input data:
{json.dumps(data, ensure_ascii=False, indent=2)}

Return a JSON object with exactly these keys (no extra text, just valid JSON):
{{
  "slide_1": {{
    "wave_label": "...",
    "period_label": "...",
    "strategy_name": "...",
    "headline_line2": "...",
    "subheadline": "...",
    "result_period": "...",
    "equity_points": "0,900 100,750 200,600 300,650 400,400 500,300 600,250 700,200 800,100 968,50"
  }},
  "slide_2": {{
    "wave_label": "...",
    "metric_period": "...",
    "result_value": "+X.X%",
    "metric_name": "...",
    "context_line1": "...",
    "context_line2": "...",
    "disclaimer": "Past performance is not indicative of future results."
  }},
  "slide_3": {{
    "wave_label": "...",
    "metrics_section_label": "...",
    "strategy_name": "...",
    "metrics": [
      {{"label": "Net Profit", "value": "+X%", "color": "accent", "context": "5yr backtest"}},
      {{"label": "Profit Factor", "value": "X.XX", "color": "accent", "context": "all trades"}},
      {{"label": "Max Drawdown", "value": "-X.X%", "color": "neg", "context": "equity"}},
      {{"label": "Sharpe Ratio", "value": "X.XX", "color": "cyan", "context": "annualized"}}
    ],
    "note": "short insightful note about risk-return quality"
  }},
  "slide_4": {{
    "wave_label": "...",
    "period_label": "...",
    "strategy_name": "...",
    "equity_points": "0,900 100,750 200,600 300,650 400,400 500,300 600,250 700,200 800,100 968,50",
    "equity_area_path": "M0,900 L100,750 L200,600 L300,650 L400,400 L500,300 L600,250 L700,200 L800,100 L968,50 L968,480 L0,480 Z",
    "x_start": "Jan 2020",
    "x_end": "Dez 2024",
    "stat_total": "+X%",
    "stat_dd": "-X%",
    "stat_trades": "X,XXX"
  }},
  "slide_5": {{
    "wave_label": "...",
    "analysis_label": "...",
    "headline": "...",
    "body_text": "1-2 sentences max, under 25 words. What drove this performance.",
    "highlight": "key insight — max 15 words",
    "tags": ["XAUUSD", "systematic", "out-of-sample"]
  }},
  "slide_6": {{
    "wave_label": "...",
    "cta_label": "...",
    "cta_headline": "...",
    "cta_body": "...",
    "cta_button_text": "wavetechtrading.com",
    "strategy_list": "Breaker · Crest · Swell · Riptide · Current · live no MQL5"
  }}
}}
"""
    response = client.messages.create(
        model="claude-sonnet-5",
        max_tokens=2000,
        messages=[{"role": "user", "content": prompt}],
    )
    raw = response.content[0].text.strip()
    # strip markdown code fences if present
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    data_out = json.loads(raw.strip())
    return [data_out[f"slide_{i}"] for i in range(1, 7)]


def generate_noticia(data: dict, language: str = "pt") -> list[dict]:
    """
    data keys: headline, source, date, event_description, price_move (opt), impact_points (opt)
    Returns list of 6 slide context dicts.
    """
    prompt = f"""
{BRAND_CONTEXT.replace('{{ language }}', language)}

Generate carousel copy for a NOTÍCIA (market news) post about gold trading.

Input data:
{json.dumps(data, ensure_ascii=False, indent=2)}

Return a JSON object with exactly these keys (no extra text, just valid JSON):
{{
  "slide_1": {{
    "news_source": "...",
    "news_date": "...",
    "headline": "...",
    "subtitle": "...",
    "teaser": "one sentence hook"
  }},
  "slide_2": {{
    "event_headline": "...",
    "event_description": "1-2 sentences max, under 25 words. What happened.",
    "key_number": "+X.X%",
    "key_number_label": "...",
    "key_number_positive": true
  }},
  "slide_3": {{
    "impact_headline": "...",
    "impact_points": ["max 7 words each", "max 3 items", "punchy and direct"],
    "price_move": "+$XX",
    "price_move_positive": true,
    "price_move_context": "intraday move",
    "price_period": "Asian session",
    "price_session": "00:00 – 08:00 UTC"
  }},
  "slide_4": {{
    "quant_headline": "...",
    "quant_insight": "key insight — max 15 words",
    "quant_explanation": "1-2 sentences max, under 25 words.",
    "quant_tags": ["systematic", "XAUUSD", "macro"]
  }},
  "slide_5": {{
    "analysis_headline": "...",
    "analysis_points": ["max 7 words each", "max 3 items", "direct and sharp"],
    "disclaimer_note": "This is not financial advice. Systematic strategies remove emotional bias from these events."
  }},
  "slide_6": {{
    "cta_headline": "...",
    "cta_body": "...",
    "cta_button_text": "wavetechtrading.com"
  }}
}}
"""
    response = client.messages.create(
        model="claude-sonnet-5",
        max_tokens=2000,
        messages=[{"role": "user", "content": prompt}],
    )
    raw = response.content[0].text.strip()
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    data_out = json.loads(raw.strip())
    return [data_out[f"slide_{i}"] for i in range(1, 7)]


def generate_educacional(data: dict, language: str = "pt") -> list[dict]:
    """
    data keys: concept (e.g. "Profit Factor"), difficulty ("iniciante"|"intermediário"|"avançado")
    Returns list of 6 slide context dicts.
    """
    prompt = f"""
{BRAND_CONTEXT.replace('{{ language }}', language)}

Generate carousel copy for an EDUCACIONAL (educational) post about quantitative trading.

Input data:
{json.dumps(data, ensure_ascii=False, indent=2)}

Return a JSON object with exactly these keys (no extra text, just valid JSON):
{{
  "slide_1": {{
    "concept_term": "PROFIT FACTOR",
    "concept_subtitle": "...",
    "concept_teaser": "one sentence hook — why this concept matters",
    "difficulty": "INTERMEDIÁRIO",
    "slide_count": "6"
  }},
  "slide_2": {{
    "concept_term": "...",
    "definition": "1-2 sentences max, under 25 words. Simple and clear.",
    "formula": "PF = Gross Profit / Gross Loss",
    "formula_label": "where PF > 1.5 is generally considered robust"
  }},
  "slide_3": {{
    "why_headline": "...",
    "why_points": ["max 7 words each", "max 3 items", "sharp and punchy"],
    "why_highlight": "key insight — max 15 words"
  }},
  "slide_4": {{
    "application_headline": "...",
    "application_insight": "how WaveTech uses this — max 15 words",
    "application_explanation": "1-2 sentences max, under 25 words.",
    "metrics_row": [
      {{"label": "WaveTech Min", "value": "1.5"}},
      {{"label": "Breaker PF", "value": "1.87"}},
      {{"label": "Industry Avg", "value": "1.2"}}
    ]
  }},
  "slide_5": {{
    "example_headline": "...",
    "example_steps": ["max 7 words each", "max 3 steps only", "concrete and short"],
    "example_result": "conclusion — max 15 words"
  }},
  "slide_6": {{
    "cta_headline": "...",
    "cta_body": "..."
  }}
}}
"""
    response = client.messages.create(
        model="claude-sonnet-5",
        max_tokens=2000,
        messages=[{"role": "user", "content": prompt}],
    )
    raw = response.content[0].text.strip()
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    data_out = json.loads(raw.strip())
    return [data_out[f"slide_{i}"] for i in range(1, 7)]
