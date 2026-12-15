# Sync Maintainers

The [maintainer sync workflow](.github/workflows/sync-maintainers.yml) runs weekly and can also be started manually. It adds members of `open-telemetry` GitHub teams whose slugs end in `-maintainers` to `people.yml`, using one batched PR. Subsequent runs update the same open PR or close it if no additions remain. Existing entries are preserved, and people are never removed.

New entries contain only a GitHub handle, with unknown fields left unset. The PR
mentions only newly added people and asks each to open a separate PR adding
their `slackMemberId` after the automated PR is merged. Slack member IDs help
the TC and other people in the community identify the correct people when
sharing sensitive information, including during security response. The workflow
does not remind people who already have an entry but lack a Slack ID.

Like the [move-to-emeritus workflow](.github/workflows/move-to-emeritus.yml), this workflow uses `OPENTELEMETRYBOT_GITHUB_TOKEN` to read organization teams and their members, create or reuse the authenticated bot's fork, commit `people.yml` on a branch there through GitHub's Git database API, and create and update pull requests upstream. The commit is built before moving the branch ref so an existing PR never temporarily loses its diff. It does not require permission to push to `open-telemetry/community`. The built-in `GITHUB_TOKEN` remains read-only and does not grant organization team access.

## Running the script locally

To preview missing maintainers locally, install [GitHub CLI](https://cli.github.com/) 2.48.0 or newer, authenticate with permission to read the teams, and run from the repository root:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r scripts/sync-maintainers/requirements.txt
python scripts/sync-maintainers/sync-maintainers.py
```

Add `--create-pr` to create or update the automated PR instead of previewing.
This mode reads `people.yml` from the upstream default branch and leaves the
local working copy unchanged.
