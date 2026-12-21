import datetime
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo

TIPS_PATH = Path(__file__).resolve().parent.parent / "tips.json"

# The team works in Tbilisi (UTC+4); GitHub runners use UTC.
TEAM_TZ = ZoneInfo("Asia/Tbilisi")

# Anchor date for deterministic rotation (Thursday, Dec 17, 2026 = Tip #0)
START_DATE = datetime.date(2026, 12, 17)
SCHEDULED_WEEKDAYS = {1, 3}  # Tuesday (1) and Thursday (3)


def count_scheduled_slots(start: datetime.date, today: datetime.date) -> int:
    if today <= start:
        return 0
    days = (today - start).days
    full_weeks, rem = divmod(days, 7)
    count = full_weeks * len(SCHEDULED_WEEKDAYS)
    for offset in range(rem + 1):
        day = start + datetime.timedelta(days=full_weeks * 7 + offset)
        if day.weekday() in SCHEDULED_WEEKDAYS:
            count += 1
    return max(count - 1, 0)


def code_to_blocks(code: str) -> list[dict]:
    blocks = []
    for line in code.splitlines():
        # Non-breaking spaces preserve indentation across Teams desktop and mobile
        preserved = line.replace(" ", "\u00a0") if line else "\u00a0"
        blocks.append(
            {
                "type": "TextBlock",
                "text": preserved,
                "fontType": "Monospace",
                "size": "Small",
                "wrap": True,
                "spacing": "None",
            }
        )
    return blocks


def build_payload(tip: dict) -> dict:
    actions = [
        {
            "type": "Action.ToggleVisibility",
            "title": "Reveal / Hide Answer",
            "targetElements": ["answerBlock"],
        }
    ]
    if tip.get("docUrl"):
        actions.append(
            {
                "type": "Action.OpenUrl",
                "title": tip.get("docTitle", "Read Docs"),
                "url": tip["docUrl"],
            }
        )

    return {
        "type": "message",
        "attachments": [
            {
                "contentType": "application/vnd.microsoft.card.adaptive",
                "contentUrl": None,
                "content": {
                    "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
                    "type": "AdaptiveCard",
                    "version": "1.5",
                    "msteams": {"width": "Full"},
                    "body": [
                        {
                            "type": "ColumnSet",
                            "columns": [
                                {
                                    "type": "Column",
                                    "width": "stretch",
                                    "items": [
                                        {
                                            "type": "TextBlock",
                                            "text": f"SWIFT NO RUST  •  {tip['topic'].upper()}  •  {tip['difficulty'].upper()}",
                                            "size": "Small",
                                            "weight": "Bolder",
                                            "color": "Accent",
                                            "wrap": True,
                                        }
                                    ],
                                },
                                {
                                    "type": "Column",
                                    "width": "auto",
                                    "items": [
                                        {
                                            "type": "TextBlock",
                                            "text": "~2 min read",
                                            "size": "Small",
                                            "isSubtle": True,
                                        }
                                    ],
                                },
                            ],
                        },
                        {
                            "type": "TextBlock",
                            "text": tip["title"],
                            "size": "Large",
                            "weight": "Bolder",
                            "wrap": True,
                            "spacing": "Small",
                        },
                        {
                            "type": "TextBlock",
                            "text": tip["prompt"],
                            "wrap": True,
                        },
                        {
                            "type": "Container",
                            "style": "emphasis",
                            "items": code_to_blocks(tip["code"]),
                        },
                        {
                            "type": "Container",
                            "id": "answerBlock",
                            "isVisible": False,
                            "style": "good",
                            "separator": True,
                            "items": [
                                {
                                    "type": "TextBlock",
                                    "text": tip["answerTitle"],
                                    "weight": "Bolder",
                                    "wrap": True,
                                },
                                {
                                    "type": "TextBlock",
                                    "text": tip["answerBody"],
                                    "wrap": True,
                                    "spacing": "Small",
                                },
                            ],
                        },
                    ],
                    "actions": actions,
                },
            }
        ],
    }


def main() -> None:
    webhook_url = os.environ["TEAMS_WEBHOOK_URL"]
    tips = json.loads(TIPS_PATH.read_text(encoding="utf-8"))

    override = os.environ.get("TIP_INDEX", "").strip()
    today = datetime.datetime.now(TEAM_TZ).date()
    index = int(override) if override else count_scheduled_slots(START_DATE, today)
    tip = tips[index % len(tips)]

    payload = json.dumps(build_payload(tip)).encode("utf-8")
    req = urllib.request.Request(
        webhook_url,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            print(f"Posted tip #{index % len(tips)} ('{tip['title']}') -> HTTP {resp.status}")
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        print(f"Webhook failed ({exc.code}): {body}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
