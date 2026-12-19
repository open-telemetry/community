#!/usr/bin/env python3
#
# Copyright The OpenTelemetry Authors
# SPDX-License-Identifier: Apache-2.0
#
import csv
import datetime
import os
import re
import time

import requests

VOTERS_ROLL_PATH = os.getenv('VOTERS_ROLL_PATH', './voters-roll.csv')
GH_TOKEN = os.getenv('GITHUB_TOKEN')
PROJECT = os.getenv("PROJECT", "opentelemetry")
SERVER = f"{PROJECT}.devstats.cncf.io"

LFX_PROJECT = os.getenv("LFX_PROJECT", "opentelemetry")
LFX_URL = "https://insights.linuxfoundation.org/api/widget/contributors/contributor-leaderboard"
LFX_PAGE_SIZE = 1000
_today = datetime.date.today()
LFX_END_DATE = os.getenv("LFX_END_DATE", _today.isoformat())
LFX_START_DATE = os.getenv("LFX_START_DATE", (_today - datetime.timedelta(days=365)).isoformat())

GH_MAX_ATTEMPTS = int(os.getenv("GITHUB_MAX_ATTEMPTS", "3"))
GH_RETRY_DELAY = 2

# The character set GitHub usernames are drawn from, capped at the 39 character
# maximum. Deliberately not the full grammar (which also forbids consecutive and
# leading or trailing hyphens) so grandfathered logins still resolve.
GH_USERNAME_RE = re.compile(r'^[A-Za-z0-9-]{1,39}$')


# Get GitHub login from lowercase username.
# Returns None for a handle that cannot be a GitHub username and for a confirmed
# missing account (404). Any other failure is retried and then raised, so a rate
# limit, an auth error or a GitHub outage aborts the run instead of quietly
# dropping an eligible voter from the roll.
def get_github_login(username):
    # The handle is a path segment of the request below, so a '/', '..', '?' or
    # '#' in it addresses a different API resource whose 'login' is not this
    # contributor's: '../orgs/open-telemetry' resolves to the org account.
    if not GH_USERNAME_RE.match(username or ""):
        print(f"Not a GitHub username, skipping: {username!r}")
        return None
    print(f"Getting GitHub login for {username}")
    url = f'https://api.github.com/users/{username}'
    headers = {}
    if GH_TOKEN:
        headers = {
            'Authorization': f'token {GH_TOKEN}'
        }

    last_error = "no attempt made"
    for attempt in range(GH_MAX_ATTEMPTS):
        time.sleep(0.1)  # Sleep for 100ms to avoid rate limiting
        try:
            response = requests.get(url, headers=headers, timeout=30)
        except requests.RequestException as err:
            last_error = f"{type(err).__name__}: {err}"
        else:
            if response.status_code == 200:
                data = response.json()
                return data['login']
            if response.status_code == 404:
                print(f"No GitHub account for {username}")
                return None
            last_error = f"HTTP {response.status_code}"
        if attempt + 1 < GH_MAX_ATTEMPTS:
            delay = GH_RETRY_DELAY * 2 ** attempt
            print(f"Failed to retrieve login for {username} ({last_error}), retrying in {delay}s")
            time.sleep(delay)

    raise RuntimeError(
        f"Failed to retrieve login for {username} after {GH_MAX_ATTEMPTS} attempt(s): "
        f"{last_error}. Aborting without writing the voters roll."
    )


# Use devstats to get users and contributions with more than 20 contributions in the last year
def get_users_and_contributions():
    print(f"Getting contributions data from {SERVER}")
    # Define the URL and headers
    url = f"https://{SERVER}/api/ds/query"
    headers = {
        'Accept': 'application/json',
        'content-type': 'application/json'
    }

    # Define the JSON payload
    payload = {
        "queries": [
            {
                "datasource": {
                    "uid": "P172949F98CB31475",
                    "type": "postgres"
                },
                "rawSql": "select sub.name as name, sub.value as contributions from (select split_part(name, '$$$', 1) as name, sum(value) as value from shdev where series = 'hdev_contributionsopentelemetryall' and period = 'y' group by split_part(name, '$$$', 1) ) sub where sub.value >= 20 order by name",
                "format": "table"
            }
        ],
        "range": {
            "from": "now",
            "to": "now"
        }
    }

    # Make the HTTP POST request
    response = requests.post(url, headers=headers, json=payload)

    # Check if the request was successful
    if response.status_code == 200:
        return response.json()
    else:
        print(f"Failed to retrieve contributions data: {response.status_code}")
        return None


# Build the devstats-derived list of [login, contributions] rows
def build_devstats_rows(data):
    frames = data['results']['A']['frames']
    rows = []

    for frame in frames:
        values = frame['data']['values']
        names = values[0]
        contributions = values[1]
        for i in range(len(names)):
            login = get_github_login(names[i])
            if login:
                rows.append([login, contributions[i]])

    return rows


# Fetch the full paginated LFX contributor list for the configured date range
def get_lfx_contributors():
    print(f"Getting LFX contributors for {LFX_PROJECT} from {LFX_START_DATE} to {LFX_END_DATE}")
    contributors = []
    offset = 0
    while True:
        params = {
            "project": LFX_PROJECT,
            "startDate": LFX_START_DATE,
            "endDate": LFX_END_DATE,
            "limit": LFX_PAGE_SIZE,
            "offset": offset,
        }
        response = requests.get(LFX_URL, params=params, timeout=30)
        response.raise_for_status()
        payload = response.json()
        contributors.extend(payload["data"])
        next_offset = payload["meta"]["offset"] + payload["meta"]["limit"]
        if next_offset >= payload["meta"]["total"]:
            break
        offset = next_offset

    print(f"Retrieved {len(contributors)} LFX contributors")
    return contributors


# Resolve an LFX contributor to a canonical GitHub login.
# LFX handle arrays are not validated against GitHub and are not ordered by
# recency, so the first entry is often a retired or renamed account. Return the
# first handle the API resolves, or None if every handle is a confirmed missing
# account. Lookup failures are raised by get_github_login, never swallowed here.
def resolve_lfx_handle(handles):
    for handle in handles:
        handle = handle.strip()
        if not handle:
            continue
        login = get_github_login(handle)
        if login:
            return login
    return None


# Merge LFX contributors into the devstats rows.
# For each LFX contributor:
#   - skip if their contribution count is below the threshold (50)
#   - skip if they have no GitHub handle at all
#   - skip if any of their handles is already present (case-insensitive)
#   - skip if none of their handles resolves to a GitHub account
#   - otherwise add the canonical login of the first handle that resolves
def merge_lfx_contributors(rows, lfx_contributors):
    existing = {row[0].lower() for row in rows}
    added = 0

    for c in lfx_contributors:
        if (c.get("contributions") or 0) < 50:
            continue
        handles = c.get("githubHandleArray") or []
        if not handles:
            continue
        if any(h.strip().lower() in existing for h in handles):
            continue
        login = resolve_lfx_handle(handles)
        if not login:
            print(f"Skipping LFX contributor with no live GitHub account: {handles}")
            continue
        if login.lower() in existing:
            continue
        rows.append([login, c["contributions"]])
        existing.add(login.lower())
        added += 1

    print(f"Added {added} new contributors from LFX")


# Write the merged list, sorted case-insensitively by GitHub login
def write_voters_rolls(rows):
    rows.sort(key=lambda r: r[0].lower())
    print(f"Writing data to {VOTERS_ROLL_PATH}")
    with open(VOTERS_ROLL_PATH, mode='w', newline='') as file:
        writer = csv.writer(file)
        writer.writerows(rows)
        file.write('\n')


devstats_data = get_users_and_contributions()
rows = build_devstats_rows(devstats_data)
merge_lfx_contributors(rows, get_lfx_contributors())
write_voters_rolls(rows)
