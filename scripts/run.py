"""
Main entry point for WaveTech Content Machine.

Usage:
  python scripts/run.py resultado --strategy Breaker --period "Julho 2026"
  python scripts/run.py noticia
  python scripts/run.py educacional --concept "Profit Factor"
  python scripts/run.py preview --type resultado        # renders slides without posting
  python scripts/run.py analytics                       # updates metrics from Instagram
"""

import sys
import os
import argparse
import json
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from config.settings import META_ACCESS_TOKEN, INSTAGRAM_ACCOUNT_ID, OUTPUT_DIR
from content_machine.analytics import init_db, get_performance_context, record_post, update_metrics
from content_machine.carousel import render_carousel, generate_equity_points, generate_area_path
from content_machine.generator import generate_resultado, generate_noticia, generate_educacional
from content_machine.instagram import post_carousel
from content_machine.news_fetcher import fetch_news, pick_best_news


def cmd_resultado(args):
    perf = get_performance_context()
    data = {
        "strategy_name": args.strategy,
        "wave_label": args.wave,
        "period": args.period,
        "net_profit": args.net_profit,
        "profit_factor": args.profit_factor,
        "sharpe": args.sharpe,
        "max_dd": args.max_dd,
        "win_rate": args.win_rate,
        "total_trades": args.total_trades,
        "performance_context": perf,
    }

    print("[generator] generating resultado copy…")
    slides = generate_resultado(data, language="pt")

    # inject equity curve SVG data into slides 1 and 4
    # use a sample rising curve if no real equity_values provided
    sample_equity = [100, 108, 115, 112, 124, 132, 129, 141, 155, 162, 170, 180]
    pts = generate_equity_points(sample_equity)
    area = generate_area_path(sample_equity)
    slides[0]["equity_points"] = pts
    slides[3]["equity_points"] = pts
    slides[3]["equity_area_path"] = area

    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    out_dir = os.path.join(OUTPUT_DIR, f"resultado_{args.strategy.lower()}_{ts}")

    print("[carousel] rendering slides…")
    png_paths = render_carousel("resultado", slides, out_dir)

    if args.post and META_ACCESS_TOKEN and INSTAGRAM_ACCOUNT_ID:
        caption = build_caption("resultado", data, slides)
        media_id = post_carousel(png_paths, caption, INSTAGRAM_ACCOUNT_ID, META_ACCESS_TOKEN)
        record_post(media_id, "resultado", args.strategy, caption, out_dir)
        print(f"[done] posted: {media_id}")
    else:
        print(f"[done] slides saved to {out_dir} (use --post to publish)")


def cmd_noticia(args):
    print("[news] fetching gold news…")
    items = fetch_news()
    news = pick_best_news(items)
    if not news:
        print("[news] no relevant news found today")
        return

    print(f"[news] selected: {news['title']}")
    slides = generate_noticia(news, language="pt")

    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    out_dir = os.path.join(OUTPUT_DIR, f"noticia_{ts}")

    print("[carousel] rendering slides…")
    png_paths = render_carousel("noticia", slides, out_dir)

    if args.post and META_ACCESS_TOKEN and INSTAGRAM_ACCOUNT_ID:
        caption = build_caption("noticia", news, slides)
        media_id = post_carousel(png_paths, caption, INSTAGRAM_ACCOUNT_ID, META_ACCESS_TOKEN)
        record_post(media_id, "noticia", "", caption, out_dir)
        print(f"[done] posted: {media_id}")
    else:
        print(f"[done] slides saved to {out_dir}")


def cmd_educacional(args):
    data = {"concept": args.concept, "difficulty": args.difficulty}
    slides = generate_educacional(data, language="pt")

    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    concept_slug = args.concept.lower().replace(" ", "_")[:20]
    out_dir = os.path.join(OUTPUT_DIR, f"edu_{concept_slug}_{ts}")

    print("[carousel] rendering slides…")
    png_paths = render_carousel("educacional", slides, out_dir)

    if args.post and META_ACCESS_TOKEN and INSTAGRAM_ACCOUNT_ID:
        caption = build_caption("educacional", data, slides)
        media_id = post_carousel(png_paths, caption, INSTAGRAM_ACCOUNT_ID, META_ACCESS_TOKEN)
        record_post(media_id, "educacional", "", caption, out_dir)
        print(f"[done] posted: {media_id}")
    else:
        print(f"[done] slides saved to {out_dir}")


def cmd_analytics(_args):
    if not META_ACCESS_TOKEN:
        print("[analytics] META_ACCESS_TOKEN not set")
        return
    update_metrics(META_ACCESS_TOKEN)
    print(get_performance_context())


def build_caption(post_type: str, data: dict, slides: list[dict]) -> str:
    slide6 = slides[5]
    cta_body = slide6.get("cta_body", "")
    tags = "#XAUUSD #GoldTrading #TradingAlgoritmico #EspecialistaAdvisor #MQL5 #QuantTrading #WaveTech"
    return f"{cta_body}\n\n{tags}\n\nwavetechtrading.com"


def main():
    init_db()
    parser = argparse.ArgumentParser(description="WaveTech Content Machine")
    sub = parser.add_subparsers(dest="cmd")

    # resultado
    p_res = sub.add_parser("resultado")
    p_res.add_argument("--strategy", default="Breaker")
    p_res.add_argument("--wave", default="WAVE 1")
    p_res.add_argument("--period", default="Julho 2026")
    p_res.add_argument("--net-profit", default="+8.3%")
    p_res.add_argument("--profit-factor", default="2.1")
    p_res.add_argument("--sharpe", default="1.6")
    p_res.add_argument("--max-dd", default="-4.2%")
    p_res.add_argument("--win-rate", default="61%")
    p_res.add_argument("--total-trades", default="47")
    p_res.add_argument("--post", action="store_true", help="publish to Instagram")

    # noticia
    p_not = sub.add_parser("noticia")
    p_not.add_argument("--post", action="store_true")

    # educacional
    p_edu = sub.add_parser("educacional")
    p_edu.add_argument("--concept", default="Profit Factor")
    p_edu.add_argument("--difficulty", default="intermediário")
    p_edu.add_argument("--post", action="store_true")

    # analytics
    sub.add_parser("analytics")

    args = parser.parse_args()
    if args.cmd == "resultado":
        cmd_resultado(args)
    elif args.cmd == "noticia":
        cmd_noticia(args)
    elif args.cmd == "educacional":
        cmd_educacional(args)
    elif args.cmd == "analytics":
        cmd_analytics(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
