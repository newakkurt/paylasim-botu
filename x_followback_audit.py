"""Read-only X follow-back audit.

This tool compares the accounts you follow with your followers and exports
accounts that do not follow you back. It NEVER follows or unfollows anyone.
It uses the official X API through Tweepy; website/browser automation is not used.
"""
from __future__ import annotations

import csv
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import tweepy


def require_credentials() -> tuple[str, str, str, str]:
    names = ("X_API_KEY", "X_API_SECRET", "X_ACCESS_TOKEN", "X_ACCESS_SECRET")
    values = tuple((os.getenv(name) or "").strip() for name in names)
    missing = [name for name, value in zip(names, values) if not value]
    if missing:
        raise RuntimeError("Missing GitHub/Render environment secrets: " + ", ".join(missing))
    return values  # type: ignore[return-value]


def collect_all(client: tweepy.Client, endpoint, user_id: str) -> dict[str, dict]:
    """Fetch every page; fail closed if any page fails or pagination is incomplete."""
    records: dict[str, dict] = {}
    token = None
    while True:
        kwargs = {"id": user_id, "max_results": 1000, "user_auth": True}
        if token:
            kwargs["pagination_token"] = token
        response = endpoint(**kwargs)
        if response.errors:
            raise RuntimeError(f"X API returned errors: {response.errors}")
        for user in response.data or []:
            records[str(user.id)] = {
                "id": str(user.id),
                "username": user.username,
                "name": user.name,
            }
        token = (response.meta or {}).get("next_token")
        if not token:
            break
    return records


def main() -> int:
    try:
        consumer_key, consumer_secret, access_token, access_secret = require_credentials()
        client = tweepy.Client(
            consumer_key=consumer_key,
            consumer_secret=consumer_secret,
            access_token=access_token,
            access_token_secret=access_secret,
            wait_on_rate_limit=False,
        )
        me = client.get_me(user_auth=True, user_fields=["username"])
        if not me.data:
            raise RuntimeError("Could not identify the authenticated X account.")
        user_id = str(me.data.id)
        print(f"Authenticated as @{me.data.username}. Reading following and followers...")

        following = collect_all(client, client.get_users_following, user_id)
        followers = collect_all(client, client.get_users_followers, user_id)

        # Only produce a result after BOTH complete lists were fetched successfully.
        not_following_back = [
            item for uid, item in following.items() if uid not in followers
        ]
        not_following_back.sort(key=lambda item: item["username"].lower())

        output_dir = Path(os.getenv("REPORT_DIR") or ".")
        output_dir.mkdir(parents=True, exist_ok=True)
        filename = f"x_not_following_back_{datetime.now(timezone.utc):%Y%m%d_%H%M%S}Z.csv"
        output_path = output_dir / filename
        with output_path.open("w", newline="", encoding="utf-8-sig") as handle:
            writer = csv.DictWriter(
                handle, fieldnames=["id", "username", "name", "profile_url"]
            )
            writer.writeheader()
            for item in not_following_back:
                writer.writerow({
                    **item,
                    "profile_url": f"https://x.com/{item['username']}",
                })

        print(f"Following: {len(following)} | Followers: {len(followers)}")
        print(f"Do not follow back: {len(not_following_back)}")
        print(f"CSV report: {output_path}")
        print("Read-only audit complete. No follow/unfollow action was performed.")
        return 0
    except Exception as exc:
        print(f"Audit failed safely: {exc}", file=sys.stderr)
        print("No partial report was generated and no account action was taken.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
