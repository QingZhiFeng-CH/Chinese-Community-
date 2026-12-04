#!/usr/bin/env python3
"""Generate a concise daily mixed-language news brief from public RSS feeds."""

import html
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse
from zoneinfo import ZoneInfo

import feedparser

MAX_ITEMS = 10
MAX_SUMMARY = 180
FEEDS = {
    "BBC News": "https://feeds.bbci.co.uk/news/rss.xml",
    "The Guardian": "https://www.theguardian.com/world/rss",
    "NPR": "https://feeds.npr.org/1001/rss.xml",
    "Reuters": "https://www.reutersagency.com/feed/?best-regions=world&post_type=best",
    "BBC 中文": "https://www.bbc.com/zhongwen/simp/index.xml",
    "联合早报": "https://www.zaobao.com/rss.xml",
    "CNA 亚太": "https://www.channelnewsasia.com/api/v1/rss-outbound-feed?_format=xml&category=8315",
    "GitHub Blog": "https://github.blog/feed/",
}

MICRO_MESSAGES = (
    "微语：今天的碎片，终会拼成明天的作品。",
    "微语：多读一点，多想一点，路便会亮一点。",
    "微语：持续的小步，也是在改变世界。",
    "微语：把今天的知识变成明天的能力。",
)


def clean_text(value):
    value = html.unescape(value or "")
    value = re.sub(r"<[^>]+>", " ", value)
    value = re.sub(r"\s+", " ", value)
    return value.strip()


def valid_item(entry):
    title = clean_text(getattr(entry, "title", ""))
    link = getattr(entry, "link", "").strip()
    if not title or not link:
        return False
    parsed = urlparse(link)
    return parsed.scheme in ("http", "https") and bool(parsed.netloc)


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

            title = clean_text(entry.title)
            title_key = " ".join(title.lower().split())
            if title_key in seen_titles:
                continue
            seen_titles.add(title_key)

            summary_source = getattr(entry, "summary", "") or getattr(entry, "description", "")
            summary = clean_text(summary_source)
            if len(summary) > MAX_SUMMARY:
                summary = summary[: MAX_SUMMARY - 3].rstrip() + "..."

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
        f"# 综合新闻简报 · {date_text}",
        "",
        f"更新时间：{stamp_text}（中国标准时间）",
        "",
    ]

    if ranked:
        for index, item in enumerate(ranked, 1):
            lines.append(f"## {index}. {item['title']}")
            if item["summary"]:
                lines.extend(["", item["summary"]])
            lines.extend(["", f"来源：[{item['source']}]({item['link']})", ""])
    else:
        lines.extend(["今日未能从公开新闻源获取到有效条目。", ""])

    message_index = china_now.timetuple().tm_yday % len(MICRO_MESSAGES)
    lines.extend([MICRO_MESSAGES[message_index], ""])

    output_dir = Path("news/daily")
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / f"{date_text}.md").write_text("\n".join(lines), encoding="utf-8")

    index_lines = ["# 每日新闻简报", "", "按日期浏览自动生成的综合新闻简报（中英文混合）：", ""]
    for news_file in sorted(output_dir.glob("*.md"), reverse=True):
        index_lines.append(f"- [{news_file.stem}](daily/{news_file.name})")
    index_lines.append("")

    news_dir = Path("news")
    news_dir.mkdir(parents=True, exist_ok=True)
    (news_dir / "README.md").write_text("\n".join(index_lines), encoding="utf-8")


if __name__ == "__main__":
    main()
