#!/usr/bin/env python3
"""Generate a concise daily technology and programming news brief."""

import html
import json
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import urlencode, urlparse
from urllib.request import Request, urlopen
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
TRANSLATE_URL = "https://translate.googleapis.com/translate_a/single"

MICRO_MESSAGES = (
    "微语：今天的碎片，终会拼成明天的作品。",
    "微语：多读一点，多想一点，路便会亮一点。",
    "微语：持续的小步，也是在改变世界。",
    "微语：把今天的知识变成明天的能力。",
)


def clean_text(value):
    value = html.unescape(value or "")
    value = re.sub(r"<[^>]+>", " ", value)
    return " ".join(value.split())


def translate_to_chinese(text):
    """Translate text with Google's public endpoint; fall back to source on errors."""
    if not text:
        return text

    params = urlencode({
        "client": "gtx",
        "sl": "auto",
        "tl": "zh-CN",
        "dt": "t",
        "q": text,
    })
    request = Request(
        f"{TRANSLATE_URL}?{params}",
        headers={"User-Agent": "Mozilla/5.0 (compatible; DailyNewsBrief/1.0)"},
    )
    try:
        with urlopen(request, timeout=10) as response:
            data = json.loads(response.read().decode("utf-8"))
        translated = "".join(
            segment[0]
            for segment in data[0]
            if segment and segment[0]
        ).strip()
        return translated or text
    except (OSError, ValueError, IndexError, TypeError):
        return text


def valid_item(entry):
    title = clean_text(getattr(entry, "title", ""))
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

            original_title = clean_text(entry.title)
            title_key = " ".join(original_title.lower().split())
            if title_key in seen_titles:
                continue
            seen_titles.add(title_key)

            summary = clean_text(getattr(entry, "summary", ""))
            if len(summary) > 120:
                summary = summary[:117].rstrip() + "..."

            ranked.append({
                "source": source,
                "title": translate_to_chinese(original_title),
                "link": entry.link.strip(),
                "summary": translate_to_chinese(summary),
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
