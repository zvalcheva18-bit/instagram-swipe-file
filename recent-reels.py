#!/usr/bin/env python3
"""Scrape the 15 most recent reels from Instagram AI/automation creators and save as a dated markdown file in the Obsidian vault."""
import sys
from datetime import datetime
from pathlib import Path

# Reuse config from scrape.py (single source of truth for accounts + token)
sys.path.insert(0, str(Path(__file__).parent))
from scrape import USERNAMES, APIFY_TOKEN, VAULT_OUTPUT_DIR, ACTOR_URL, first_nonempty_line, fmt_int

import requests

POSTS_PER_PROFILE = 50  # fetch enough to guarantee 15 videos after filtering
TOP_N = 15


def run_scraper():
    payload = {
        "directUrls": [f"https://www.instagram.com/{u}/" for u in USERNAMES],
        "resultsType": "posts",
        "resultsLimit": POSTS_PER_PROFILE,
        "searchType": "user",
        "addParentData": False,
    }
    print(f"Calling Apify (apify/instagram-scraper) for {len(USERNAMES)} profiles, {POSTS_PER_PROFILE} posts each...", flush=True)
    r = requests.post(ACTOR_URL, params={"token": APIFY_TOKEN}, json=payload, timeout=900)
    r.raise_for_status()
    return r.json()


def pick_recent_reels(items):
    """Filter to videos only, sort by timestamp (newest first), take top N per creator."""
    by_user = {u: [] for u in USERNAMES}
    for item in items:
        owner = item.get("ownerUsername")
        if owner not in by_user:
            continue
        if item.get("type") != "Video":
            continue
        by_user[owner].append(item)
    for u in by_user:
        by_user[u].sort(
            key=lambda p: p.get("timestamp") or "",
            reverse=True,
        )
        by_user[u] = by_user[u][:TOP_N]
    return by_user


def build_markdown(by_user):
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    lines = [
        "# Instagram Recent Reels",
        "",
        f"*Generated: {now}*",
        f"*Source: {TOP_N} most recent reels per creator, sorted newest-first, from {len(USERNAMES)} AI/automation accounts*",
        "",
        "> Script = caption text. Apify does not transcribe spoken audio — if a creator's script lives in the voiceover, it won't appear here.",
        "",
        "---",
        "",
    ]
    for username in USERNAMES:
        posts = by_user.get(username, [])
        lines.append(f"## @{username}")
        lines.append("")
        if not posts:
            lines.append("_No reels returned._")
            lines.append("")
            lines.append("---")
            lines.append("")
            continue
        for i, p in enumerate(posts, 1):
            views = fmt_int(p.get("videoViewCount") or p.get("videoPlayCount"))
            likes = fmt_int(p.get("likesCount"))
            comments = fmt_int(p.get("commentsCount"))
            caption = (p.get("caption") or "").strip()
            hook = first_nonempty_line(caption)
            hashtags = " ".join(f"#{h}" for h in (p.get("hashtags") or []))
            post_url = p.get("url") or f"https://www.instagram.com/p/{p.get('shortCode', '')}/"
            post_date = p.get("timestamp", "unknown date")

            lines.append(f"### Reel {i} — posted {post_date}")
            lines.append(f"**Views:** {views} | **Likes:** {likes} | **Comments:** {comments}")
            lines.append(f"**Link:** {post_url}")
            lines.append("")
            lines.append("**Hook:**")
            lines.append(f"> {hook}")
            lines.append("")
            lines.append("**Full Script:**")
            lines.append("```")
            lines.append(caption if caption else "(no caption)")
            lines.append("```")
            lines.append("")
            if hashtags:
                lines.append(f"**Hashtags:** {hashtags}")
                lines.append("")
            lines.append("---")
            lines.append("")
    return "\n".join(lines)


def main():
    items = run_scraper()
    print(f"Got {len(items)} total posts.", flush=True)
    by_user = pick_recent_reels(items)
    for u, posts in by_user.items():
        print(f"  @{u}: {len(posts)} reels")
    md = build_markdown(by_user)
    VAULT_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y-%m-%d")
    out = VAULT_OUTPUT_DIR / f"Instagram Recent Reels {stamp}.md"
    out.write_text(md)
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
