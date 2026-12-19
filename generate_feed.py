#!/usr/bin/env python3
"""Generate an RSS 2.0 feed (feed.xml) from the public Telegram channel web preview."""

from __future__ import annotations

import email.utils
import html as htmllib
import os
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

CHANNEL = os.environ.get("TELEGRAM_CHANNEL", "quantin").strip().lstrip("@")
SOURCE_URL = f"https://t.me/s/{CHANNEL}"
CHANNEL_URL = f"https://t.me/{CHANNEL}"
OUTPUT_FILE = os.environ.get("OUTPUT_FILE", "feed.xml")


def fetch_html(url: str) -> str:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
            ),
            "Accept-Language": "vi-VN,vi;q=0.9,en-US;q=0.8,en;q=0.7",
        },
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.read().decode("utf-8", errors="replace")


def clean_text(raw_html: str) -> str:
    text = re.sub(r"<br\s*/?>", "\n", raw_html, flags=re.I)
    text = re.sub(r"<[^>]+>", "", text)
    text = htmllib.unescape(text)
    lines = [line.strip() for line in text.splitlines()]
    return "\n".join(line for line in lines if line).strip()


def make_title(text: str, post_id: str) -> str:
    first_line = text.splitlines()[0].strip() if text else f"Post {post_id}"
    if len(first_line) > 140:
        cut = first_line[:137].rsplit(" ", 1)[0]
        return (cut or first_line[:137]) + "..."
    return first_line


def parse_posts(doc: str) -> tuple[str, list[dict]]:
    title_match = re.search(
        r'<meta\s+property="og:title"\s+content="([^"]+)"', doc, flags=re.I
    )
    feed_title = (
        htmllib.unescape(title_match.group(1)).strip()
        if title_match
        else f"Telegram @{CHANNEL}"
    )

    items: list[dict] = []
    wraps = doc.split('class="tgme_widget_message_wrap')
    for wrap in wraps[1:]:
        post_m = re.search(r'data-post="([^"]+)"', wrap)
        if not post_m:
            continue
        post_id = post_m.group(1)
        link = f"https://t.me/{post_id}"

        text_m = re.search(
            r'class="tgme_widget_message_text[^"]*"[^>]*>(.*?)</div>',
            wrap,
            flags=re.S,
        )
        text = clean_text(text_m.group(1)) if text_m else ""

        img_m = re.search(
            r"tgme_widget_message_photo_wrap[^>]*background-image:url\('([^']+)'\)",
            wrap,
        )
        image_url = htmllib.unescape(img_m.group(1)) if img_m else None

        if not text and not image_url:
            continue

        time_m = re.search(r'<time[^>]+datetime="([^"]+)"', wrap)
        if time_m:
            dt = datetime.fromisoformat(time_m.group(1).replace("Z", "+00:00"))
        else:
            dt = datetime.now(timezone.utc)

        items.append(
            {
                "id": post_id,
                "title": make_title(text, post_id),
                "link": link,
                "description": text or f"[Media] {link}",
                "pub_date": email.utils.format_datetime(dt.astimezone(timezone.utc)),
                "dt": dt,
                "image": image_url,
            }
        )

    items.sort(key=lambda x: x["dt"], reverse=True)
    return feed_title, items


def build_rss(feed_title: str, items: list[dict]) -> bytes:
    rss = ET.Element("rss", {"version": "2.0"})
    channel = ET.SubElement(rss, "channel")
    ET.SubElement(channel, "title").text = feed_title
    ET.SubElement(channel, "link").text = CHANNEL_URL
    ET.SubElement(channel, "description").text = f"RSS feed generated from {CHANNEL_URL}"
    ET.SubElement(channel, "language").text = "vi"
    if items:
        ET.SubElement(channel, "lastBuildDate").text = items[0]["pub_date"]

    for item in items:
        el = ET.SubElement(channel, "item")
        ET.SubElement(el, "title").text = item["title"]
        ET.SubElement(el, "link").text = item["link"]
        guid = ET.SubElement(el, "guid", {"isPermaLink": "true"})
        guid.text = item["link"]
        ET.SubElement(el, "description").text = item["description"]
        ET.SubElement(el, "pubDate").text = item["pub_date"]
        if item["image"]:
            ET.SubElement(
                el,
                "enclosure",
                {"url": item["image"], "type": "image/jpeg", "length": "0"},
            )

    ET.indent(rss, space="  ")
    return b'<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(
        rss, encoding="utf-8", xml_declaration=False
    ) + b"\n"


def main() -> int:
    doc = fetch_html(SOURCE_URL)
    feed_title, items = parse_posts(doc)
    if not items:
        print(f"No posts parsed from {SOURCE_URL}", file=sys.stderr)
        return 1

    xml_bytes = build_rss(feed_title, items)
    with open(OUTPUT_FILE, "wb") as f:
        f.write(xml_bytes)

    print(f"Wrote {len(items)} items to {OUTPUT_FILE} (channel: {feed_title})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
