#!/usr/bin/env python3
"""Generate a concise daily technology and programming news brief."""

from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse
from zoneinfo import ZoneInfo

import feedparser

MAX_ITEMS = 10
ARCHIVE_DAYS = 7
FEEDS = {
    "GitHub Blog": "https://github.blog/feed/",
    "Microsoft DevBlogs": "https://devblogs.microsoft.com/feed/",
    "InfoQ China": "https://feed.infoq.cn/",
    "Hacker News": "https://hnrss.org/frontpage",
    "LWN.net": "https://lwn.net/headlines/rss",
}

MICRO_MESSAGES = (
    "微语：今天的碎片，终会拼成明天的作品。",
    "微语：多读一点，多想一点，路便会亮一点。",
    "微语：持续的小步，也是在改变世界。",
    "微语：把今天的知识变成明天的能力。",
)


def valid_item(entry):
    title = getattr(entry, "title", "").strip()
    link = getattr(entry, "link", "").strip()
    if not title or not link:
        return False
    parsed = urlparse(link)
    return parsed.scheme in ("http", "https") and bool(parsed.netloc)


def prune_old_archives(output_dir):
    """Keep only the newest ARCHIVE_DAYS daily markdown files."""
    news_files = sorted(output_dir.glob("*.md"), reverse=True)
    for old_file in news_files[ARCHIVE_DAYS:]:
        old_file.unlink()


def main():
    china_now = datetime.now(ZoneInfo("Asia/Shanghai"))
    date_text = china_now.strftime("%Y-%m-%d")
    stamp_text = china_now.strftime("%Y-%m-%d %H:%M")

    ranked = []
    seen_titles = set()

    for source, feed_url in FEEDS.items():
        try:
            feed = feedparser.parse(feed_url)
        except Exception:
            continue

        for entry in feed.entries:
            if not valid_item(entry):
                continue

            title = entry.title.strip()
            title_key = " ".join(title.lower().split())
            if title_key in seen_titles:
                continue
            seen_titles.add(title_key)

            summary = getattr(entry, "summary", "").strip()
            summary = " ".join(summary.replace("\n", " ").split())
            if len(summary) > 120:
                summary = summary[:117].rstrip() + "..."

            ranked.append({
                "source": source,
                "title": title,
                "link": entry.link.strip(),
                "summary": summary,
            })

            if len(ranked) >= MAX_ITEMS:
                break
        if len(ranked) >= MAX_ITEMS:
            break

    lines = [
        f"# 科技与编程新闻简报 · {date_text}",
        "",
        f"更新时间：{stamp_text}（中国标准时间）",
        "",
    ]

    if ranked:
        for index, item in enumerate(ranked, 1):
            lines.append(f"## {index}. {item['title']}")
            if item["summary"]:
                lines.append("")
                lines.append(item["summary"])
            lines.extend(["", f"来源：[{item['source']}]({item['link']})", ""])
    else:
        lines.extend(["今日未能从公开新闻源获取到有效条目。", ""])

    message_index = china_now.timetuple().tm_yday % len(MICRO_MESSAGES)
    lines.append(MICRO_MESSAGES[message_index])
    lines.append("")

    output_dir = Path("news/daily")
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"{date_text}.md"
    output_path.write_text("\n".join(lines), encoding="utf-8")

    prune_old_archives(output_dir)

    index_path = Path("news/README.md")
    index_lines = [
        "# 每日新闻简报",
        "",
        "按日期浏览自动生成的科技与编程新闻简报（归档保留最近 7 天）：",
        "",
    ]
    for news_file in sorted(output_dir.glob("*.md"), reverse=True):
        news_date = news_file.stem
        index_lines.append(f"- [{news_date}](daily/{news_file.name})")
    index_lines.append("")
    index_path.parent.mkdir(parents=True, exist_ok=True)
    index_path.write_text("\n".join(index_lines), encoding="utf-8")


if __name__ == "__main__":
    main()
