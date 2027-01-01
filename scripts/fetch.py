"""Fetch the public GitHub data and the sky over Istanbul for the profile pictures and write them to data.json.

Weather data by Open-Meteo.com, CC BY 4.0.
"""

import json
import math
import os
import subprocess
import sys
import urllib.request
from datetime import datetime, timezone

LOGIN = "emresimseeek"
LATITUDE, LONGITUDE = 41.01, 28.98  # Istanbul
QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection { contributionCalendar { weeks { contributionDays { contributionCount } } } }
    repositories(first: 50, privacy: PUBLIC, isFork: false, ownerAffiliations: OWNER,
                 orderBy: {field: PUSHED_AT, direction: DESC}) {
      nodes {
        name
        latestRelease { tagName }
        primaryLanguage { name color }
        languages(first: 6, orderBy: {field: SIZE, direction: DESC}) { edges { size node { name color } } }
        defaultBranchRef { target { ... on Commit { history(first: 12) { nodes {
          messageHeadline committedDate author { user { login } } } } } } }
      }
    }
  }
}"""


def token():
    """The workflow passes GITHUB_TOKEN; on a developer's machine the gh login is used."""
    return os.environ.get("GITHUB_TOKEN") or subprocess.run(
        ["gh", "auth", "token"], check=True, capture_output=True, text=True).stdout.strip()


def sun_height(now):
    """Height of the sun over the horizon in degrees, good to about one degree."""
    day = now.timetuple().tm_yday
    hour = now.hour + now.minute / 60
    b = math.tau * (day - 81) / 364
    equation = 9.87 * math.sin(2 * b) - 7.53 * math.cos(b) - 1.5 * math.sin(b)  # minutes
    angle = math.radians(15 * (hour + LONGITUDE / 15 + equation / 60 - 12))
    tilt = math.radians(-23.44 * math.cos(math.tau / 365 * (day + 10)))
    latitude = math.radians(LATITUDE)
    return math.degrees(math.asin(
        math.sin(latitude) * math.sin(tilt) + math.cos(latitude) * math.cos(tilt) * math.cos(angle)))


def phase(now):
    height = sun_height(now)
    return "day" if height > 6 else "dusk" if height > -6 else "night"


def kind(code):
    """One of the pictures for a WMO weather code."""
    if code <= 1:
        return "clear"
    if code == 2:
        return "cloudy"
    if code == 3:
        return "overcast"
    if code in (45, 48):
        return "fog"
    if code in (71, 73, 75, 77, 85, 86):
        return "snow"
    return "storm" if code >= 95 else "rain"


def weather():
    url = f"https://api.open-meteo.com/v1/forecast?latitude={LATITUDE}&longitude={LONGITUDE}&current=weather_code"
    try:
        with urllib.request.urlopen(url, timeout=15) as response:
            return kind(json.load(response)["current"]["weather_code"])
    except (OSError, ValueError, KeyError, TypeError) as error:
        # The commits are worth a new picture without the weather too.
        print(f"::warning::No weather, a clear sky is drawn: {error!r}")
        return "clear"


def main(path):
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": LOGIN}}).encode(),
        headers={"Authorization": f"Bearer {token()}", "Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=30) as response:
        answer = json.load(response)
    if answer.get("errors"):
        sys.exit(f"GitHub refused the query: {answer['errors']}")
    user = answer["data"]["user"]

    commits, languages, projects = [], {}, {}
    for repo in user["repositories"]["nodes"]:
        name = repo["name"]
        projects[name] = {"release": (repo["latestRelease"] or {}).get("tagName"),
                          "language": repo["primaryLanguage"]}
        for edge in repo["languages"]["edges"]:
            entry = languages.setdefault(edge["node"]["name"], {"color": edge["node"]["color"], "size": 0})
            entry["size"] += edge["size"]
        if name == LOGIN or not repo["defaultBranchRef"]:
            continue
        for commit in repo["defaultBranchRef"]["target"]["history"]["nodes"]:
            author = (commit["author"]["user"] or {}).get("login")
            if author == LOGIN and not commit["messageHeadline"].startswith("Merge "):
                commits.append({"repo": name, "date": commit["committedDate"], "text": commit["messageHeadline"]})

    # At most four per repository, so one busy day in one of them does not fill the whole screen.
    commits.sort(key=lambda c: c["date"], reverse=True)
    seen, recent = {}, []
    for commit in commits:
        seen[commit["repo"]] = seen.get(commit["repo"], 0) + 1
        if seen[commit["repo"]] <= 4:
            recent.append(commit)
    weeks = [sum(d["contributionCount"] for d in w["contributionDays"])
             for w in user["contributionsCollection"]["contributionCalendar"]["weeks"]]
    top = sorted(languages.items(), key=lambda item: -item[1]["size"])[:8]
    with open(path, "w") as file:
        json.dump({"sky": {"phase": phase(datetime.now(timezone.utc)), "weather": weather()}, "commits": recent[:16], "weeks": weeks[-20:], "projects": projects,
                   "languages": [{"name": n, **v} for n, v in top]}, file, indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main(sys.argv[1])
