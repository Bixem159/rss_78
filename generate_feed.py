#!/usr/bin/env python3
"""Generate RSS 2.0 feeds (feeds/<channel>.xml) from public Telegram channels."""

from __future__ import annotations

import email.utils
import html as htmllib
import os
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

CHANNELS_FILE = Path(os.environ.get("CHANNELS_FILE", "channels.txt"))
OUTPUT_DIR = Path(os.environ.get("OUTPUT_DIR", "feeds"))


def load_channels(path: Path) -> list[str]:
    channels: list[str] = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.split("#", 1)[0].strip().lstrip("@")
        if line and line not in channels:
            channels.append(line)
    return channels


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


def parse_posts(channel: str, doc: str) -> tuple[str, list[dict]]:
    title_match = re.search(
        r'<meta\s+property="og:title"\s+content="([^"]+)"', doc, flags=re.I
    )
    feed_title = (
        htmllib.unescape(title_match.group(1)).strip()
        if title_match
        else f"Telegram @{channel}"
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


def build_rss(channel: str, feed_title: str, items: list[dict]) -> bytes:
    channel_url = f"https://t.me/{channel}"
    rss = ET.Element("rss", {"version": "2.0"})
    ch = ET.SubElement(rss, "channel")
    ET.SubElement(ch, "title").text = feed_title
    ET.SubElement(ch, "link").text = channel_url
    ET.SubElement(ch, "description").text = f"RSS feed generated from {channel_url}"
    ET.SubElement(ch, "language").text = "vi"
    if items:
        ET.SubElement(ch, "lastBuildDate").text = items[0]["pub_date"]

    for item in items:
        el = ET.SubElement(ch, "item")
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
    return (
        b'<?xml version="1.0" encoding="UTF-8"?>\n'
        + ET.tostring(rss, encoding="utf-8", xml_declaration=False)
        + b"\n"
    )


def main() -> int:
    channels = load_channels(CHANNELS_FILE)
    if not channels:
        print(f"No channels found in {CHANNELS_FILE}", file=sys.stderr)
        return 1

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    errors = 0

    for channel in channels:
        source_url = f"https://t.me/s/{channel}"
        out_path = OUTPUT_DIR / f"{channel}.xml"
        try:
            doc = fetch_html(source_url)
            feed_title, items = parse_posts(channel, doc)
            if not items:
                print(f"[WARN] No posts parsed for @{channel}", file=sys.stderr)
                continue
            out_path.write_bytes(build_rss(channel, feed_title, items))
            print(f"[OK] @{channel}: {len(items)} items -> {out_path} ({feed_title})")
        except Exception as exc:
            errors += 1
            print(f"[ERR] @{channel}: {exc}", file=sys.stderr)

    return 1 if errors == len(channels) else 0


if __name__ == "__main__":
    raise SystemExit(main())
