"""Fetch the public GitHub data for the profile pictures and write it to data.json."""

import json
import os
import subprocess
import sys
import urllib.request

LOGIN = "emresimseeek"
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
        json.dump({"commits": recent[:16], "weeks": weeks[-20:], "projects": projects,
                   "languages": [{"name": n, **v} for n, v in top]}, file, indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main(sys.argv[1])
