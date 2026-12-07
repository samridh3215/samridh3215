#!/usr/bin/env python3
"""Rewrite the contributions block in README.md from live GitHub search results.

Query (PRs):    author:USER type:pr -user:USER  (merged or open only)
Query (issues): author:USER type:issue -user:USER
Requires the `gh` CLI with GH_TOKEN set (preinstalled on Actions runners).
"""
import json, os, re, subprocess, sys

USER = os.environ.get("GH_USER", "samridh3215")
README = os.path.join(os.path.dirname(__file__), "..", "..", "README.md")
START, END = "<!--CONTRIBUTIONS:START-->", "<!--CONTRIBUTIONS:END-->"

# Practice / workshop repos you don't want showing up. Edit freely.
EXCLUDE = {
    "RIT3shSapata/sgw-training",
    "Saksham-13/learning-bootstrap",
    "Saksham-13/Hackerspace-recruitment",
    "SarthakSKumar/Intro-to-Git-and-Github-workshop",
}


def search(kind):
    q = f"author:{USER} type:{kind} -user:{USER}"
    out = subprocess.run(
        ["gh", "api", "-X", "GET", "search/issues", "-f", f"q={q}", "-f", "per_page=100"],
        capture_output=True, text=True, check=True).stdout
    return json.loads(out)["items"]


def repo_of(item):
    return item["repository_url"].split("/repos/")[1]


def stars(repo):
    try:
        out = subprocess.run(["gh", "api", f"repos/{repo}", "--jq", ".stargazers_count"],
                             capture_output=True, text=True, check=True).stdout.strip()
        n = int(out)
        return f"{n/1000:.1f}k" if n >= 1000 else str(n)
    except Exception:
        return None


def state(item):
    if item.get("pull_request", {}).get("merged_at"):
        return "merged"
    return item["state"]  # open / closed


def main():
    prs = [p for p in search("pr") if repo_of(p) not in EXCLUDE and state(p) in ("merged", "open")]
    issues = [i for i in search("issue") if repo_of(i) not in EXCLUDE]

    order = {"merged": 0, "open": 1}
    badge = {"merged": "🟣 merged", "open": "🟢 open"}
    by_repo = {}
    for p in prs:
        by_repo.setdefault(repo_of(p), []).append(p)

    lines = []
    for repo, items in sorted(by_repo.items(), key=lambda kv: (min(order[state(i)] for i in kv[1]), kv[0].lower())):
        s = stars(repo)
        star = f" ⭐ {s}" if s else ""
        lines.append(f"- **[{repo}](https://github.com/{repo})**{star}")
        for p in sorted(items, key=lambda i: (order[state(i)], i["number"])):
            lines.append(f"  - {badge[state(p)]} · [{p['title']}]({p['html_url']})")

    if issues:
        lines += ["", "**Issues reported**", ""]
        for i in sorted(issues, key=lambda i: (repo_of(i).lower(), i["number"])):
            mark = "✅" if i["state"] == "closed" else "🟢"
            lines.append(f"- {mark} [{repo_of(i)}#{i['number']}]({i['html_url']}) · {i['title']}")

    block = f"{START}\n" + "\n".join(lines) + f"\n{END}"
    text = open(README, encoding="utf-8").read()
    pat = re.compile(re.escape(START) + r".*?" + re.escape(END), re.S)
    if not pat.search(text):
        sys.exit("markers not found in README.md")
    new = pat.sub(lambda _: block, text)
    if new != text:
        open(README, "w", encoding="utf-8").write(new)
        print("README updated")
    else:
        print("no changes")


if __name__ == "__main__":
    main()
