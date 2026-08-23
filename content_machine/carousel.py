"""Renders Jinja2 HTML slide templates to 1080x1080 PNG images via Playwright."""

import os
from pathlib import Path
from jinja2 import Environment, FileSystemLoader, select_autoescape
from playwright.sync_api import sync_playwright

TEMPLATES_DIR = Path(__file__).parent.parent / "templates"
SLIDE_PX = 1080


def _jinja_env() -> Environment:
    return Environment(
        loader=FileSystemLoader(str(TEMPLATES_DIR)),
        autoescape=select_autoescape(["html"]),
    )


def render_slide(template_path: str, context: dict) -> str:
    """Renders one slide template with context and returns HTML string."""
    env = _jinja_env()
    # template_path relative to TEMPLATES_DIR, e.g. "resultado/slide_1_capa.html"
    tmpl = env.get_template(template_path)
    return tmpl.render(**context)


def html_to_png(html: str, out_path: str) -> str:
    """Renders an HTML string to a 1080x1080 PNG. Returns out_path."""
    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=os.environ.get(
                "PLAYWRIGHT_CHROMIUM_PATH",
                "/opt/pw-browsers/chromium/chrome",
            )
        )
        page = browser.new_page(viewport={"width": SLIDE_PX, "height": SLIDE_PX})
        page.set_content(html, wait_until="networkidle")
        page.screenshot(path=out_path, clip={"x": 0, "y": 0, "width": SLIDE_PX, "height": SLIDE_PX})
        browser.close()
    return out_path


def render_carousel(post_type: str, slides_context: list[dict], output_dir: str) -> list[str]:
    """
    Renders a full carousel (6 slides) to PNG files.

    post_type: "resultado" | "noticia" | "educacional"
    slides_context: list of 6 dicts, one per slide
    output_dir: directory to write slide_1.png … slide_6.png

    Returns list of PNG paths.
    """
    slide_templates = {
        "resultado":   ["slide_1_capa", "slide_2_big_number", "slide_3_metrics",
                        "slide_4_equity", "slide_5_analysis", "slide_6_cta"],
        "noticia":     ["slide_1_capa", "slide_2_fato", "slide_3_impacto_ouro",
                        "slide_4_quant_view", "slide_5_nossa_posicao", "slide_6_cta"],
        "educacional": ["slide_1_capa", "slide_2_definicao", "slide_3_por_que",
                        "slide_4_aplicacao", "slide_5_exemplo", "slide_6_cta"],
    }

    names = slide_templates[post_type]
    os.makedirs(output_dir, exist_ok=True)
    png_paths = []

    for i, (name, ctx) in enumerate(zip(names, slides_context), start=1):
        template_path = f"{post_type}/{name}.html"
        html = render_slide(template_path, ctx)
        out = os.path.join(output_dir, f"slide_{i}.png")
        html_to_png(html, out)
        png_paths.append(out)
        print(f"  rendered {out}")

    return png_paths


def generate_equity_points(values: list[float], width: int = 968, height: int = 480) -> str:
    """Converts a list of equity values to SVG polyline points string."""
    if not values:
        return ""
    min_v, max_v = min(values), max(values)
    rng = max_v - min_v or 1
    n = len(values)
    pts = []
    for i, v in enumerate(values):
        x = int(i / (n - 1) * width) if n > 1 else 0
        y = int(height - ((v - min_v) / rng) * (height * 0.85) - height * 0.05)
        pts.append(f"{x},{y}")
    return " ".join(pts)


def generate_area_path(values: list[float], width: int = 968, height: int = 480) -> str:
    """Builds an SVG path with area fill below the equity curve."""
    if not values:
        return ""
    min_v, max_v = min(values), max(values)
    rng = max_v - min_v or 1
    n = len(values)

    def pt(i, v):
        x = int(i / (n - 1) * width) if n > 1 else 0
        y = int(height - ((v - min_v) / rng) * (height * 0.85) - height * 0.05)
        return x, y

    coords = [pt(i, v) for i, v in enumerate(values)]
    line = " ".join(f"L{x},{y}" for x, y in coords[1:])
    x0, y0 = coords[0]
    x_last = coords[-1][0]
    return f"M{x0},{y0} {line} L{x_last},{height} L{x0},{height} Z"
