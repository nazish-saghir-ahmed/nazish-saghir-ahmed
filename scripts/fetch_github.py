"""Fetch GitHub profile, contribution calendar, pinned repos, and languages."""

from __future__ import annotations

import base64
import datetime as dt
import json
import os
import urllib.error
import urllib.request
from typing import Any

GRAPHQL_URL = "https://api.github.com/graphql"
REST_URL = "https://api.github.com"

GRAPHQL_QUERY = """
query($login: String!) {
  user(login: $login) {
    login
    name
    bio
    location
    company
    websiteUrl
    avatarUrl(size: 240)
    status {
      message
    }
    followers {
      totalCount
    }
    repositories(
      first: 30
      ownerAffiliations: OWNER
      isFork: false
      privacy: PUBLIC
      orderBy: {field: STARGAZERS, direction: DESC}
    ) {
      totalCount
      nodes {
        name
        description
        url
        stargazerCount
        forkCount
        primaryLanguage {
          name
          color
        }
        languages(first: 8, orderBy: {field: SIZE, direction: DESC}) {
          edges {
            size
            node {
              name
              color
            }
          }
        }
      }
    }
    pinnedItems(first: 4, types: REPOSITORY) {
      nodes {
        ... on Repository {
          name
          description
          url
          stargazerCount
          forkCount
          primaryLanguage {
            name
            color
          }
        }
      }
    }
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            contributionCount
            date
          }
        }
      }
    }
  }
}
"""

DEFAULT_LANG_COLORS = {
    "Python": "#3572A5",
    "TypeScript": "#3178c6",
    "JavaScript": "#f1e05a",
    "Go": "#00ADD8",
    "Rust": "#dea584",
    "HTML": "#e34c26",
    "CSS": "#563d7c",
    "Vue": "#41b883",
    "Shell": "#89e051",
    "Java": "#b07219",
    "C++": "#f34b7d",
    "C": "#555555",
    "C#": "#178600",
    "Ruby": "#701516",
    "PHP": "#4F5D95",
    "Markdown": "#083fa1",
}


def _http_json(
    url: str,
    *,
    method: str = "GET",
    payload: dict[str, Any] | None = None,
    token: str | None = None,
) -> Any:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "code-pet-profile-generator",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = None
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"

    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _fetch_avatar_b64(url: str) -> str:
    if not url:
        return ""
    try:
        req = urllib.request.Request(
            url, headers={"User-Agent": "code-pet-profile-generator"}
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            raw = resp.read()
            ctype = resp.headers.get("Content-Type", "image/jpeg").split(";")[0]
            return f"data:{ctype};base64,{base64.b64encode(raw).decode('ascii')}"
    except Exception:
        return ""


def _compute_streaks(weeks: list[dict[str, Any]]) -> dict[str, Any]:
    all_days = []
    week_totals = []
    for w in weeks:
        days = w.get("contributionDays", [])
        all_days.extend(days)
        week_totals.append(sum(d.get("contributionCount", 0) for d in days))

    # Daily streaks
    best_streak = 0
    running = 0
    for d in all_days:
        if d.get("contributionCount", 0) > 0:
            running += 1
            best_streak = max(best_streak, running)
        else:
            running = 0

    # Current daily streak (allow today to be 0 if yesterday was active)
    current_streak = 0
    if all_days:
        idx = len(all_days) - 1
        if all_days[idx].get("contributionCount", 0) == 0 and idx > 0:
            idx -= 1
        while idx >= 0 and all_days[idx].get("contributionCount", 0) > 0:
            current_streak += 1
            idx -= 1

    # Weekly streak & quiet weeks
    quiet_weeks = 0
    for wt in reversed(week_totals):
        if wt == 0:
            quiet_weeks += 1
        else:
            break

    weekly_streak = 0
    check_weeks = week_totals[:-1] if week_totals and week_totals[-1] == 0 else week_totals
    for wt in reversed(check_weeks):
        if wt > 0:
            weekly_streak += 1
        else:
            break

    last_26 = weeks[-26:] if len(weeks) >= 26 else weeks
    return {
        "current_streak": current_streak,
        "best_streak": best_streak,
        "weekly_streak": min(weekly_streak, 52),
        "quiet_weeks": quiet_weeks,
        "last_26_weeks": last_26,
    }


def _fetch_via_graphql(username: str, token: str) -> dict[str, Any]:
    res = _http_json(
        GRAPHQL_URL,
        method="POST",
        payload={"query": GRAPHQL_QUERY, "variables": {"login": username}},
        token=token,
    )
    if "errors" in res and not res.get("data", {}).get("user"):
        raise RuntimeError(f"GraphQL error: {res['errors']}")

    user = res["data"]["user"]
    if not user:
        raise RuntimeError(f"GitHub user '{username}' not found")

    cal = user["contributionsCollection"]["contributionCalendar"]
    weeks = cal["weeks"]
    streaks = _compute_streaks(weeks)

    # Top languages weighted by byte size across owned non-fork repos
    lang_sizes: dict[str, int] = {}
    lang_colors: dict[str, str] = {}
    for repo in user["repositories"]["nodes"]:
        for edge in repo.get("languages", {}).get("edges", []):
            name = edge["node"]["name"]
            color = edge["node"].get("color") or DEFAULT_LANG_COLORS.get(name, "#60a5fa")
            lang_sizes[name] = lang_sizes.get(name, 0) + edge["size"]
            lang_colors[name] = color

    total_bytes = sum(lang_sizes.values()) or 1
    top_languages = [
        {
            "name": name,
            "color": lang_colors[name],
            "percent": max(1, round(size * 100 / total_bytes)),
        }
        for name, size in sorted(lang_sizes.items(), key=lambda kv: kv[1], reverse=True)[:5]
    ]

    # Pinned repos, padded with top-starred repos up to 4
    pinned = [r for r in user.get("pinnedItems", {}).get("nodes", []) if r]
    seen = {r["name"] for r in pinned}
    for r in user["repositories"]["nodes"]:
        if len(pinned) >= 4:
            break
        if r["name"] not in seen:
            pinned.append(r)
            seen.add(r["name"])

    repos = [
        {
            "name": r["name"],
            "description": r.get("description") or "No description provided.",
            "url": r["url"],
            "stars": r.get("stargazerCount", 0),
            "forks": r.get("forkCount", 0),
            "language": (r.get("primaryLanguage") or {}).get("name") or "Code",
            "language_color": (r.get("primaryLanguage") or {}).get("color") or "#60a5fa",
        }
        for r in pinned[:4]
    ]

    total_contrib = cal["totalContributions"]
    return {
        "login": user["login"],
        "name": user.get("name") or user["login"],
        "bio": user.get("bio") or "",
        "status": (user.get("status") or {}).get("message") or "",
        "location": user.get("location") or "",
        "company": user.get("company") or "",
        "website": user.get("websiteUrl") or "",
        "avatar_b64": _fetch_avatar_b64(user.get("avatarUrl", "")),
        "followers": user["followers"]["totalCount"],
        "repo_count": user["repositories"]["totalCount"],
        "total_contributions": total_contrib,
        "repos": repos,
        "languages": top_languages,
        **streaks,
    }


def _fetch_via_rest(username: str) -> dict[str, Any]:
    """Fallback when GITHUB_TOKEN is unavailable (e.g., local preview)."""
    user = _http_json(f"{REST_URL}/users/{username}")
    raw_repos = _http_json(
        f"{REST_URL}/users/{username}/repos?sort=updated&per_page=30&type=owner"
    )
    own_repos = [r for r in raw_repos if not r.get("fork")]
    own_repos.sort(key=lambda r: r.get("stargazers_count", 0), reverse=True)

    lang_counts: dict[str, int] = {}
    for r in own_repos:
        lang = r.get("language")
        if lang:
            lang_counts[lang] = lang_counts.get(lang, 0) + 1
    total_lang = sum(lang_counts.values()) or 1
    top_languages = [
        {
            "name": name,
            "color": DEFAULT_LANG_COLORS.get(name, "#60a5fa"),
            "percent": max(1, round(cnt * 100 / total_lang)),
        }
        for name, cnt in sorted(lang_counts.items(), key=lambda kv: kv[1], reverse=True)[:5]
    ]

    repos = [
        {
            "name": r["name"],
            "description": r.get("description") or "No description provided.",
            "url": r["html_url"],
            "stars": r.get("stargazers_count", 0),
            "forks": r.get("forks_count", 0),
            "language": r.get("language") or "Code",
            "language_color": DEFAULT_LANG_COLORS.get(r.get("language") or "", "#60a5fa"),
        }
        for r in own_repos[:4]
    ]

    # Build a synthetic 26-week calendar from recent public events as a preview
    events = []
    try:
        events = _http_json(f"{REST_URL}/users/{username}/events/public?per_page=100")
    except Exception:
        pass
    day_counts: dict[str, int] = {}
    for ev in events:
        day = (ev.get("created_at") or "")[:10]
        if day:
            day_counts[day] = day_counts.get(day, 0) + 1

    today = dt.date.today()
    start = today - dt.timedelta(days=26 * 7 - 1)
    weeks = []
    for w_idx in range(26):
        days = []
        for d_idx in range(7):
            cur = start + dt.timedelta(days=w_idx * 7 + d_idx)
            iso = cur.isoformat()
            days.append({"date": iso, "contributionCount": day_counts.get(iso, 0)})
        weeks.append({"contributionDays": days})

    streaks = _compute_streaks(weeks)
    total_contrib = sum(day_counts.values())

    return {
        "login": user["login"],
        "name": user.get("name") or user["login"],
        "bio": user.get("bio") or "",
        "status": "",
        "location": user.get("location") or "",
        "company": user.get("company") or "",
        "website": user.get("blog") or "",
        "avatar_b64": _fetch_avatar_b64(user.get("avatar_url", "")),
        "followers": user.get("followers", 0),
        "repo_count": user.get("public_repos", len(own_repos)),
        "total_contributions": total_contrib,
        "repos": repos,
        "languages": top_languages,
        **streaks,
    }


def fetch_github_profile(username: str, token: str | None = None) -> dict[str, Any]:
    token = token or os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        try:
            return _fetch_via_graphql(username, token)
        except urllib.error.HTTPError as exc:
            if exc.code in (401, 403):
                return _fetch_via_rest(username)
            raise
    return _fetch_via_rest(username)
