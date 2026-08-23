"""Fetches gold/trading news from RSS feeds and filters for relevance."""

import feedparser
import httpx
from datetime import datetime, timezone

FEEDS = [
    "https://feeds.reuters.com/reuters/businessNews",
    "https://www.kitco.com/rss/kitco-news.xml",
    "https://www.investing.com/rss/news_285.rss",  # gold
]

GOLD_KEYWORDS = [
    "gold", "xauusd", "xau", "precious metals", "bullion",
    "fed", "federal reserve", "interest rate", "inflation", "cpi",
    "dollar", "usd", "dxy", "safe haven", "risk off",
]


def fetch_news(max_items: int = 10) -> list[dict]:
    """Returns list of dicts: title, summary, source, published_at, url."""
    results = []

    for url in FEEDS:
        try:
            feed = feedparser.parse(url)
            for entry in feed.entries:
                title = getattr(entry, "title", "")
                summary = getattr(entry, "summary", "")
                combined = (title + " " + summary).lower()

                if not any(kw in combined for kw in GOLD_KEYWORDS):
                    continue

                published_at = None
                if hasattr(entry, "published_parsed") and entry.published_parsed:
                    published_at = datetime(*entry.published_parsed[:6], tzinfo=timezone.utc)

                results.append({
                    "title": title,
                    "summary": summary[:400],
                    "source": feed.feed.get("title", url),
                    "published_at": published_at.isoformat() if published_at else None,
                    "url": getattr(entry, "link", ""),
                })
        except Exception as e:
            print(f"[news_fetcher] failed {url}: {e}")
            continue

    # sort by recency, deduplicate by title prefix
    results.sort(key=lambda x: x["published_at"] or "", reverse=True)
    seen = set()
    deduped = []
    for item in results:
        key = item["title"][:40].lower()
        if key not in seen:
            seen.add(key)
            deduped.append(item)

    return deduped[:max_items]


def pick_best_news(items: list[dict]) -> dict | None:
    """Returns the most relevant/recent item, or None if empty."""
    return items[0] if items else None
