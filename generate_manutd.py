#!/usr/bin/env python3
"""Fetch upcoming & live Manchester United matches from ESPN API into feeds/manutd.json.

Output keeps the exact ESPN scoreboard {"events": [...]} shape expected by
tvOS-Launcher's HomeDashboard.parseEspnEvents().
"""

from __future__ import annotations

import json
import sys
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

TEAM_ID = "360"  # Manchester United
ENDPOINTS = [
    f"https://site.api.espn.com/apis/site/v2/sports/soccer/eng.1/teams/{TEAM_ID}/schedule?fixture=true",
    f"https://site.api.espn.com/apis/site/v2/sports/soccer/all/teams/{TEAM_ID}/schedule?fixture=true",
    f"https://site.api.espn.com/apis/site/v2/sports/soccer/eng.1/teams/{TEAM_ID}/schedule",
    f"https://site.api.espn.com/apis/site/v2/sports/soccer/all/teams/{TEAM_ID}/schedule",
]
OUTPUT_PATH = Path("feeds/manutd.json")


def fetch_json(url: str) -> dict:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
            ),
            "Accept": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def parse_dt(raw: str) -> datetime:
    if not raw:
        return datetime.max.replace(tzinfo=timezone.utc)
    return datetime.fromisoformat(raw.replace("Z", "+00:00"))


def main() -> int:
    events_by_id: dict[str, dict] = {}
    last_err: Exception | None = None

    for url in ENDPOINTS:
        try:
            data = fetch_json(url)
            for ev in data.get("events", []) or []:
                eid = str(ev.get("id") or ev.get("name") or "")
                if eid and eid not in events_by_id:
                    events_by_id[eid] = ev
        except Exception as exc:
            last_err = exc
            print(f"[WARN] {url}: {exc}", file=sys.stderr)

    if not events_by_id:
        print(f"[ERR] Could not fetch Man Utd schedule: {last_err}", file=sys.stderr)
        return 1

    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(hours=4)

    upcoming: list[dict] = []
    for ev in events_by_id.values():
        dt = parse_dt(ev.get("date", ""))
        status_type = ((ev.get("status") or {}).get("type") or {})
        state = str(status_type.get("state") or "").lower()
        if state == "in" or dt >= cutoff:
            upcoming.append(ev)

    upcoming.sort(key=lambda e: parse_dt(e.get("date", "")))
    selected = upcoming[:15]

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "team": "Manchester United",
        "teamId": TEAM_ID,
        "updatedAt": now.isoformat(),
        "events": selected,
    }
    OUTPUT_PATH.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"[OK] Manchester United: {len(selected)} upcoming/live events -> {OUTPUT_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
