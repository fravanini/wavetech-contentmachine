"""Collects Instagram Insights and stores them in SQLite for the feedback loop."""

import sqlite3
import httpx
from datetime import datetime, timezone
from config.settings import DB_PATH

GRAPH_BASE = "https://graph.facebook.com/v21.0"
INSIGHT_FIELDS = "impressions,reach,saved,likes,comments_count,shares"


def init_db():
    con = sqlite3.connect(DB_PATH)
    con.executescript("""
        CREATE TABLE IF NOT EXISTS posts (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            media_id    TEXT UNIQUE,
            post_type   TEXT,
            strategy    TEXT,
            caption     TEXT,
            posted_at   TEXT,
            carousel_dir TEXT
        );
        CREATE TABLE IF NOT EXISTS metrics (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            media_id    TEXT,
            fetched_at  TEXT,
            impressions INTEGER,
            reach       INTEGER,
            saved       INTEGER,
            likes       INTEGER,
            comments    INTEGER,
            shares      INTEGER,
            FOREIGN KEY(media_id) REFERENCES posts(media_id)
        );
    """)
    con.commit()
    con.close()


def record_post(media_id: str, post_type: str, strategy: str, caption: str, carousel_dir: str):
    con = sqlite3.connect(DB_PATH)
    con.execute(
        "INSERT OR IGNORE INTO posts (media_id, post_type, strategy, caption, posted_at, carousel_dir) "
        "VALUES (?,?,?,?,?,?)",
        (media_id, post_type, strategy, caption,
         datetime.now(timezone.utc).isoformat(), carousel_dir),
    )
    con.commit()
    con.close()


def fetch_insights(media_id: str, access_token: str) -> dict:
    resp = httpx.get(
        f"{GRAPH_BASE}/{media_id}/insights",
        params={
            "metric": INSIGHT_FIELDS,
            "access_token": access_token,
        },
        timeout=30,
    )
    resp.raise_for_status()
    data = {item["name"]: item["values"][0]["value"] for item in resp.json().get("data", [])}
    return data


def update_metrics(access_token: str):
    """Fetches fresh insights for all tracked posts and saves them."""
    con = sqlite3.connect(DB_PATH)
    media_ids = [row[0] for row in con.execute("SELECT media_id FROM posts").fetchall()]
    con.close()

    for mid in media_ids:
        try:
            ins = fetch_insights(mid, access_token)
            con = sqlite3.connect(DB_PATH)
            con.execute(
                "INSERT INTO metrics (media_id, fetched_at, impressions, reach, saved, likes, comments, shares) "
                "VALUES (?,?,?,?,?,?,?,?)",
                (mid, datetime.now(timezone.utc).isoformat(),
                 ins.get("impressions", 0), ins.get("reach", 0),
                 ins.get("saved", 0), ins.get("likes", 0),
                 ins.get("comments_count", 0), ins.get("shares", 0)),
            )
            con.commit()
            con.close()
            print(f"[analytics] updated {mid}: {ins}")
        except Exception as e:
            print(f"[analytics] failed {mid}: {e}")


def get_performance_context() -> str:
    """Returns a summary of top-performing post types for the generator prompt."""
    con = sqlite3.connect(DB_PATH)
    rows = con.execute("""
        SELECT p.post_type, p.strategy,
               AVG(m.impressions) avg_imp,
               AVG(m.saved) avg_saved,
               AVG(m.reach) avg_reach,
               COUNT(*) n
        FROM posts p
        JOIN metrics m ON p.media_id = m.media_id
        GROUP BY p.post_type, p.strategy
        ORDER BY avg_saved DESC
        LIMIT 10
    """).fetchall()
    con.close()

    if not rows:
        return "No performance data yet."

    lines = ["Top performing content (by saves):"]
    for row in rows:
        lines.append(
            f"  {row[0]} / {row[1]}: "
            f"avg impressions={row[2]:.0f}, avg saves={row[3]:.1f}, reach={row[4]:.0f} (n={row[5]})"
        )
    return "\n".join(lines)
