#!/usr/bin/env python3
#
# Copyright The OpenTelemetry Authors
# SPDX-License-Identifier: Apache-2.0
#
import argparse
import base64
import json
import subprocess
import time
from pathlib import Path
from urllib.parse import urlencode

import yaml

ORG = "open-telemetry"
REPOSITORY = f"{ORG}/community"
PEOPLE_FILE = Path(__file__).resolve().parents[1] / "people.yml"
BRANCH = "automation/sync-maintainers"
PR_TITLE = "Add missing maintainers to people.yml"


def github_command(command, **kwargs):
    try:
        result = subprocess.run(
            command, capture_output=True, text=True, check=True, **kwargs
        )
    except subprocess.CalledProcessError as error:
        if error.stderr:
            error.add_note(error.stderr.strip())
        raise
    return json.loads(result.stdout)


def github_api(endpoint, method="GET", data=None):
    command = ["gh", "api", "--method", method, endpoint]
    if data is not None:
        command.extend(["--input", "-"])
    return github_command(
        command, input=json.dumps(data) if data is not None else None
    )


def github_list(endpoint):
    pages = github_command(["gh", "api", "--paginate", "--slurp", endpoint])
    return [item for page in pages for item in page]


def get_maintainers():
    maintainers = {}
    for team in github_list(f"orgs/{ORG}/teams?per_page=100"):
        if not team["slug"].endswith("-maintainers"):
            continue
        for member in github_list(
            f"orgs/{ORG}/teams/{team['slug']}/members?per_page=100"
        ):
            login = member["login"]
            maintainers.setdefault(login.casefold(), login)
    return sorted(maintainers.values())


def add_missing_people(content, maintainers):
    metadata = yaml.safe_load(content)
    people = metadata["people"]
    known = {login.casefold() for login in people}
    added = []
    for login in sorted(maintainers):
        if login.casefold() not in known:
            people[login] = {}
            known.add(login.casefold())
            added.append(login)
    if not added:
        return content, added
    metadata["people"] = dict(sorted(people.items()))
    return yaml.safe_dump(metadata, allow_unicode=True, sort_keys=False), added


def build_pr_body(added):
    mentions = "\n".join(f"- @{login}" for login in added)
    return (
        "## Add missing maintainers to people.yml\n\n"
        "These members of `open-telemetry` teams ending in `-maintainers` "
        "are missing from `people.yml`:\n\n"
        f"{mentions}\n\n"
        "If you are mentioned above, please open a **separate PR** adding your "
        "`slackMemberId` to your entry in `people.yml` once this PR is merged. "
        "You are also welcome to add your name and company.\n\n"
        "This helps the Technical Committee and other people in the community "
        "identify the correct people when sharing sensitive information, "
        "including during security response. Slack display names can be "
        "duplicated, so please provide your member ID rather than your display name.\n\n"
        "To find your member ID in the CNCF Slack workspace, open your profile "
        "and select the three-dot menu, then **Copy member ID**.\n\n"
        "This PR adds only GitHub handles. Unknown Slack IDs are left unset, "
        "and existing entries are not removed or updated.\n"
    )


def ensure_fork():
    fork = github_api(f"repos/{REPOSITORY}/forks", "POST", {})["full_name"]
    for attempt in range(12):
        try:
            github_api(f"repos/{fork}/git/refs/heads")
            return fork
        except subprocess.CalledProcessError:
            if attempt == 11:
                raise
            time.sleep(5)


def list_open_prs(owner, base):
    query = urlencode({
        "head": f"{owner}:{BRANCH}", "base": base, "state": "open", "per_page": 100,
    })
    return github_list(f"repos/{REPOSITORY}/pulls?{query}")


def create_or_update_pr(fork, base, body):
    endpoint = f"repos/{REPOSITORY}/pulls"
    head = f"{fork.split('/')[0]}:{BRANCH}"
    try:
        return github_api(endpoint, "POST", {
            "title": PR_TITLE,
            "body": body,
            "head": head,
            "base": base,
        })["html_url"]
    except subprocess.CalledProcessError:
        for pr in list_open_prs(fork.split('/')[0], base):
            return github_api(f"{endpoint}/{pr['number']}", "PATCH", {
                "title": PR_TITLE,
                "body": body,
            })["html_url"]
        raise


def create_maintainer_pr(maintainers):
    endpoint = f"repos/{REPOSITORY}"
    base = github_api(endpoint)["default_branch"]
    base_sha = github_api(f"{endpoint}/git/ref/heads/{base}")["object"]["sha"]
    people = github_api(f"{endpoint}/contents/people.yml?ref={base_sha}")
    original = base64.b64decode(people["content"]).decode("utf-8")
    content, added = add_missing_people(original, maintainers)
    if not added:
        owner = github_api("user")["login"]
        for pr in list_open_prs(owner, base):
            github_api(f"{endpoint}/pulls/{pr['number']}", "PATCH", {"state": "closed"})
        print("All maintainers are already in people.yml.")
        return None

    fork = ensure_fork()
    base_tree = github_api(f"{endpoint}/git/commits/{base_sha}")["tree"]["sha"]
    tree = github_api(f"repos/{fork}/git/trees", "POST", {
        "base_tree": base_tree,
        "tree": [{
            "path": "people.yml", "mode": "100644", "type": "blob", "content": content,
        }],
    })["sha"]
    commit = github_api(f"repos/{fork}/git/commits", "POST", {
        "message": PR_TITLE, "tree": tree, "parents": [base_sha],
    })["sha"]
    refs = github_list(f"repos/{fork}/git/matching-refs/heads/{BRANCH}")
    if any(ref["ref"] == f"refs/heads/{BRANCH}" for ref in refs):
        github_api(f"repos/{fork}/git/refs/heads/{BRANCH}", "PATCH", {
            "sha": commit, "force": True,
        })
    else:
        github_api(f"repos/{fork}/git/refs", "POST", {
            "ref": f"refs/heads/{BRANCH}", "sha": commit,
        })
    return create_or_update_pr(fork, base, build_pr_body(added))


def main():
    parser = argparse.ArgumentParser(
        description="Find maintainers missing from people.yml. Dry run by default."
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--write", action="store_true", help="Update people.yml")
    mode.add_argument("--create-pr", action="store_true", help="Create or update a PR")
    parser.add_argument("--body-file", type=Path, help="Write the PR description here")
    args = parser.parse_args()
    if args.create_pr and args.body_file:
        parser.error("--body-file cannot be used with --create-pr")

    maintainers = get_maintainers()
    if args.create_pr:
        url = create_maintainer_pr(maintainers)
        if url:
            print(f"PR: {url}")
        return

    content, added = add_missing_people(
        PEOPLE_FILE.read_text(encoding="utf-8"), maintainers
    )
    body = build_pr_body(added)
    if added:
        print(body)
        if args.write:
            PEOPLE_FILE.write_text(content, encoding="utf-8")
    else:
        print("All maintainers are already in people.yml.")
    if args.body_file:
        args.body_file.write_text(body, encoding="utf-8")


if __name__ == "__main__":
    main()
