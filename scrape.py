#!/usr/bin/env python3
"""Scrape top 10 videos from 8 Instagram AI/automation creators and save as a markdown swipe file in the Obsidian vault."""
import os
import sys
from datetime import datetime
from pathlib import Path

import requests
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env")

APIFY_TOKEN = os.environ.get("APIFY_TOKEN")
if not APIFY_TOKEN:
    sys.exit("APIFY_TOKEN missing from .env")

VAULT_OUTPUT_DIR = Path("/Users/Zlatismac/Desktop/my-second-brain/competitors")

USERNAMES = [
    "liambuilds.ai",
    "aiwithremy",
    "byjoeym",
    "raycfu",
    "samdespomarketing",
    "buildwithcody",
    "buildwithcormac",
    "olivermerrick___",
    "mr.eflow",
    "duncanrogoff",
    "chase.h.ai",
    "yleintech",
]

POSTS_PER_PROFILE = 50
TOP_N = 10
ACTOR_URL = "https://api.apify.com/v2/acts/apify~instagram-scraper/run-sync-get-dataset-items"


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


def pick_top_videos(items):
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
            key=lambda p: (p.get("videoViewCount") or p.get("videoPlayCount") or p.get("likesCount") or 0),
            reverse=True,
        )
        by_user[u] = by_user[u][:TOP_N]
    return by_user


def first_nonempty_line(text):
    if not text:
        return "(no caption)"
    for line in text.split("\n"):
        line = line.strip()
        if line:
            return line
    return "(no caption)"


def fmt_int(n):
    return f"{n:,}" if isinstance(n, int) else "?"


def build_markdown(by_user):
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    lines = [
        "# Instagram AI Creator Swipe File",
        "",
        f"*Generated: {now}*",
        f"*Source: top {TOP_N} videos per creator, ranked by view count, from {len(USERNAMES)} AI/automation accounts*",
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
            lines.append("_No videos returned._")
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
            post_url = p.get("url") or f"https://www.instagram.com/p/{p.get('shortCode','')}/"

            lines.append(f"### Script {i} — {views} views")
            lines.append(f"**Likes:** {likes} | **Comments:** {comments}")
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
    by_user = pick_top_videos(items)
    for u, posts in by_user.items():
        print(f"  @{u}: {len(posts)} videos")
    md = build_markdown(by_user)
    VAULT_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y-%m-%d")
    out = VAULT_OUTPUT_DIR / f"Instagram Swipe File {stamp}.md"
    out.write_text(md)
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
