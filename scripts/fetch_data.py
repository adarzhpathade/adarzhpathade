"""Fetches the contribution calendar and featured repos into data/contributions.json.

Uses $GITHUB_TOKEN (Actions) or falls back to `gh auth token` locally.
"""
import json
import os
import subprocess
import urllib.request
from pathlib import Path

USER = "adarzhpathade"
OUT = Path(__file__).resolve().parent.parent / "data" / "contributions.json"

QUERY = """query($u:String!){user(login:$u){
 contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}
 pinnedItems(first:6,types:REPOSITORY){nodes{... on Repository{name description primaryLanguage{name} stargazerCount url}}}
 repositories(first:6,orderBy:{field:PUSHED_AT,direction:DESC},privacy:PUBLIC,isFork:false){nodes{name description primaryLanguage{name} stargazerCount url}}
}}"""


def token():
    t = os.environ.get("GITHUB_TOKEN")
    if t:
        return t
    return subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, check=True).stdout.strip()


def main():
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"u": USER}}).encode(),
        headers={"Authorization": f"bearer {token()}", "Content-Type": "application/json", "User-Agent": "readme-cards"},
    )
    user = json.load(urllib.request.urlopen(req))["data"]["user"]
    cal = user["contributionsCollection"]["contributionCalendar"]
    days = [d for w in cal["weeks"] for d in w["contributionDays"]]
    repos = user["pinnedItems"]["nodes"] or user["repositories"]["nodes"]
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps({"total": cal["totalContributions"], "days": days, "repos": repos}, indent=1), encoding="utf-8")
    print(f"{len(days)} days, {cal['totalContributions']} contributions, {len(repos)} repos")


if __name__ == "__main__":
    main()
