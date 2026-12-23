"""Official X API v2 follow manager. Opt-in and dry-run by default.

Kimlik dogrulama: X_USER_ACCESS_TOKEN (OAuth2, follows.read/write) VEYA
X_API_KEY/X_API_SECRET/X_ACCESS_TOKEN/X_ACCESS_SECRET (OAuth1 kullanici baglami).

Optional variables:
X_TARGET_USER_IDS: comma-separated numeric IDs to follow (explicit allow-list).
X_FOLLOW_MIN_FOLLOWERS: minimum public follower count for follow candidates (default 1000).
X_CLEANUP_NONFOLLOWERS: true to remove non-reciprocal follows.
X_UNFOLLOW_MAX_FOLLOWERS: sadece bu takipci sayisinin altindakiler takipten cikarilir (default 2000).
X_UNFOLLOW_START / X_UNFOLLOW_RAMP_STEP / X_UNFOLLOW_DAILY_MAX / X_UNFOLLOW_RAMP_STEP:
    kademeli gunluk takipten cikarma hedefi (default 12 baslar, her gun +6, max 45).
X_DAILY_ACTION_CAP: requested cap, clamped to 70 combined actions/day.
X_FOLLOW_DRY_RUN: true by default.
"""
import json
import os
from datetime import date, datetime, timezone
from pathlib import Path

import requests

API = "https://api.x.com/2"
ROOT = Path(__file__).resolve().parent
STATE_FILE = ROOT / "x_follow_state.json"
HARD_DAILY_CAP = 70
TIMEOUT = 30
AUTH_BOX = [None]


def env(name, default=""):
    return os.getenv(name, default).strip()


def _setup_auth():
    token = env("X_USER_ACCESS_TOKEN")
    if token:
        AUTH_BOX[0] = None
        return {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    ck, cs, at, tok_secret = env("X_API_KEY"), env("X_API_SECRET"), env("X_ACCESS_TOKEN"), env("X_ACCESS_SECRET")
    if all([ck, cs, at, tok_secret]):
        from requests_oauthlib import OAuth1
        AUTH_BOX[0] = OAuth1(ck, cs, at, tok_secret)
        return {"Content-Type": "application/json"}
    raise RuntimeError("X kimlik bilgisi eksik: X_USER_ACCESS_TOKEN veya X_API_KEY/X_API_SECRET/X_ACCESS_TOKEN/X_ACCESS_SECRET gerekli.")


def _request(method, path, *, params=None, body=None):
    headers = _setup_auth()
    response = requests.request(
        method, f"{API}{path}", headers=headers, params=params, json=body, auth=AUTH_BOX[0], timeout=TIMEOUT
    )
    if response.status_code == 402:
        raise RuntimeError("X API 402 Payment Required: krediler tukenmis. X Developer Console'dan kredi yukleyin.")
    if response.status_code == 429:
        raise RuntimeError("X API 429 rate limit: islem guvenlik icin durduruldu; daha sonra tekrar dene.")
    if response.status_code in (401, 403):
        raise RuntimeError(f"X API yetki hatasi {response.status_code}: token/izinleri kontrol et. {response.text[:200]}")
    response.raise_for_status()
    return response.json() if response.content else {}


def _paginate(path, params):
    values, token = [], None
    while True:
        query = dict(params)
        query["max_results"] = 1000
        if token:
            query["pagination_token"] = token
        result = _request("GET", path, params=query)
        values.extend(result.get("data", []))
        token = (result.get("meta") or {}).get("next_token")
        if not token:
            return values


def _load_state():
    try:
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {"date": "", "actions": 0, "history": []}


def _save_state(state):
    STATE_FILE.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")


def _users_by_id(ids):
    found = {}
    for start in range(0, len(ids), 100):
        batch = ids[start:start + 100]
        if not batch:
            continue
        result = _request(
            "GET", "/users", params={"ids": ",".join(batch), "user.fields": "public_metrics"}
        )
        for user in result.get("data", []):
            found[user["id"]] = user
    return found


def run():
    if env("ENABLE_X_AUTO_FOLLOW").lower() != "true":
        print("??? X follow manager kapali. ENABLE_X_AUTO_FOLLOW=true olmadan islem yapilmaz.")
        return

    user_id = env("X_USER_ID") or env("X_ACCESS_TOKEN").split("-")[0]
    if not user_id.isdigit():
        raise RuntimeError("X_USER_ID sayisal kullanici ID'si olarak tanimlanmali (veya X_ACCESS_TOKEN '<id>-...' bicimli olmali).")

    dry_run = env("X_FOLLOW_DRY_RUN", "true").lower() != "false"
    requested_cap = int(env("X_DAILY_ACTION_CAP", "70"))
    cap = min(HARD_DAILY_CAP, max(1, requested_cap))
    today = datetime.now(timezone.utc).date().isoformat()
    state = _load_state()
    if state.get("date") != today:
        state = {"date": today, "actions": 0, "ramp_start_date": state.get("ramp_start_date", ""), "history": state.get("history", [])}
    remaining = max(0, cap - int(state.get("actions", 0)))

    # Kademeli takipten cikarma hedefi: ilk gun start, her gun step artar, daily_max'ta durur.
    first_day = state.get("ramp_start_date") or today
    state["ramp_start_date"] = first_day
    try:
        day_index = (date.fromisoformat(today) - date.fromisoformat(first_day)).days
    except Exception:
        day_index = 0
    unfollow_daily_max = max(0, int(env("X_UNFOLLOW_DAILY_MAX", "45")))
    ramp_start = max(0, int(env("X_UNFOLLOW_START", "12")))
    ramp_step = max(1, int(env("X_UNFOLLOW_RAMP_STEP", "6")))
    unfollow_target = min(unfollow_daily_max, ramp_start + ramp_step * max(0, day_index))

    following = _paginate(f"/users/{user_id}/following", {"user.fields": "public_metrics"})
    following_ids = {u["id"] for u in following}
    followers = _paginate(f"/users/{user_id}/followers", {"user.fields": "public_metrics"})
    follower_ids = {u["id"] for u in followers}

    target_ids = list(dict.fromkeys(x for x in env("X_TARGET_USER_IDS").split(",") if x.strip().isdigit()))
    min_followers = max(0, int(env("X_FOLLOW_MIN_FOLLOWERS", "1000")))
    cleanup = env("X_CLEANUP_NONFOLLOWERS", "false").lower() == "true"
    unfollow_max = max(0, int(env("X_UNFOLLOW_MAX_FOLLOWERS", "2000")))

    follow_candidates = [x for x in target_ids if x not in following_ids]
    metrics = _users_by_id(list(dict.fromkeys(follow_candidates + list(following_ids)))) if (follow_candidates or cleanup) else {}

    follow_plan, unfollow_plan = [], []
    for target_id in follow_candidates:
        user = metrics.get(target_id, {})
        count = (user.get("public_metrics") or {}).get("followers_count", 0)
        if count >= min_followers:
            follow_plan.append(("follow", target_id, user.get("username", "?"), count))
    follow_plan.sort(key=lambda x: x[3], reverse=True)  # en populer / en cok etkilesimli hesaplar once

    if cleanup:
        for target_id in following_ids - follower_ids:
            user = metrics.get(target_id, {})
            count = (user.get("public_metrics") or {}).get("followers_count", 0)
            if count < unfollow_max:
                unfollow_plan.append(("unfollow", target_id, user.get("username", "?"), count))
        unfollow_plan.sort(key=lambda x: x[3])  # en kucuk hesaplar once

    unfollow_budget = min(remaining, unfollow_target, len(unfollow_plan))
    plan = unfollow_plan[:unfollow_budget]
    follow_budget = max(0, remaining - len(plan))
    plan += follow_plan[:follow_budget]

    print(f"X hesabi: {user_id} | takip edilen: {len(following_ids)} | seni takip eden: {len(follower_ids)}")
    print(f"Gun: {today} | gun sirasi: {day_index} | bugunku takipten cikarma hedefi: {unfollow_target} (<{unfollow_max} takipci)")
    print(f"Plan: {len(plan)} islem (unfollow {len(unfollow_plan[:unfollow_budget])}, follow {len(plan) - len(unfollow_plan[:unfollow_budget])}) | gunluk kalan: {remaining} | limit: {cap} | dry_run={dry_run}")
    for action, target_id, username, count in plan:
        print(f"{'[DRY-RUN] ' if dry_run else ''}{action} @{username} (followers={count}, id={target_id})")
        if dry_run:
            continue
        if action == "follow":
            _request("POST", f"/users/{user_id}/following", body={"target_user_id": target_id})
        else:
            _request("DELETE", f"/users/{user_id}/following/{target_id}")
        state["actions"] = int(state.get("actions", 0)) + 1
        state.setdefault("history", []).append({
            "date": today, "action": action, "target_user_id": target_id,
            "username": username, "followers_count": count
        })
        state["history"] = state["history"][-1000:]
        _save_state(state)

    print("Bitti. API izinleri/erisimi uygun degilse islem yapilmaz; 429/402 durumunda tum tur durdurulur.")


if __name__ == "__main__":
    run()
