# Copyright The OpenTelemetry Authors
# SPDX-License-Identifier: Apache-2.0

import base64
import importlib.util
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from urllib.parse import parse_qs, urlsplit

import yaml

SCRIPT = Path(__file__).parents[1] / "sync-maintainers.py"
SPEC = importlib.util.spec_from_file_location("sync_maintainers", SCRIPT)
sync = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(sync)


class MaintainerSyncTest(unittest.TestCase):
    def test_github_api_passes_json_on_stdin(self):
        with mock.patch.object(sync.subprocess, "run") as run:
            run.return_value.stdout = '{"sha": "result-sha"}'
            self.assertEqual(
                {"sha": "result-sha"}, sync.github_api("endpoint", "PATCH", {"force": True})
            )
        run.assert_called_once_with(
            ["gh", "api", "--method", "PATCH", "endpoint", "--input", "-"],
            input=json.dumps({"force": True}),
            capture_output=True,
            text=True,
            check=True,
        )

    def test_github_list_flattens_all_pages(self):
        pages = [[{"login": "alice"}], [{"login": "bob"}]]
        with mock.patch.object(sync.subprocess, "run") as run:
            run.return_value.stdout = json.dumps(pages)
            self.assertEqual(pages[0] + pages[1], sync.github_list("endpoint"))
        self.assertIn("--paginate", run.call_args.args[0])
        self.assertIn("--slurp", run.call_args.args[0])

    def test_selects_maintainer_teams_and_deduplicates_members(self):
        responses = {
            "orgs/open-telemetry/teams?per_page=100": [
                {"slug": "java-maintainers"},
                {"slug": "java-approvers"},
                {"slug": "maintainers-emeritus"},
                {"slug": "go-maintainers"},
            ],
            "orgs/open-telemetry/teams/java-maintainers/members?per_page=100": [
                {"login": "Alice"}, {"login": "bob"},
            ],
            "orgs/open-telemetry/teams/go-maintainers/members?per_page=100": [
                {"login": "alice"}, {"login": "carol"},
            ],
        }
        with mock.patch.object(sync, "github_list", side_effect=responses.__getitem__):
            self.assertEqual(["Alice", "bob", "carol"], sync.get_maintainers())

    def test_adds_only_missing_people_and_preserves_metadata(self):
        metadata = {
            "teams": {"technical-committee": ["Alice"]},
            "people": {
                "Alice": {"name": "Álice", "slackMemberId": "U123"},
                "carol": {"company": "Example"},
                "former-maintainer": {"name": "Former Maintainer"},
            },
        }
        content, added = sync.add_missing_people(
            yaml.safe_dump(metadata), ["alice", "bob", "BOB", "carol"]
        )
        updated = yaml.safe_load(content)
        self.assertEqual(["BOB"], added)
        self.assertEqual(sorted(updated["people"]), list(updated["people"]))
        self.assertEqual({}, updated["people"].pop("BOB"))
        self.assertEqual(metadata, updated)

        body = sync.build_pr_body(added)
        self.assertIn("- @BOB", body)
        self.assertNotIn("@alice", body)
        self.assertNotIn("@carol", body)
        self.assertIn("separate PR", body)
        self.assertIn("once this PR is merged", body)

    def test_no_additions_preserves_original_text(self):
        original = "# People\nteams: {}\npeople:\n  Alice: {}\n"
        content, added = sync.add_missing_people(original, ["alice"])
        self.assertEqual(original, content)
        self.assertEqual([], added)

    def test_ensure_fork_waits_for_git_refs(self):
        error = subprocess.CalledProcessError(1, ["gh", "api"])
        with (
            mock.patch.object(sync, "github_api", side_effect=[
                {"full_name": "bot/community"}, error, [{"ref": "refs/heads/main"}],
            ]),
            mock.patch.object(sync.time, "sleep") as sleep,
        ):
            self.assertEqual("bot/community", sync.ensure_fork())
        sleep.assert_called()

    def test_create_pr_commits_upstream_file_to_fork(self):
        original = "people:\n  alice:\n    slackMemberId: U123\n"
        for existing in (False, True):
            with self.subTest(existing=existing):
                refs = [{"ref": f"refs/heads/{sync.BRANCH}-other"}]
                if existing:
                    refs.append({"ref": f"refs/heads/{sync.BRANCH}"})
                with (
                    mock.patch.object(sync, "github_api", side_effect=[
                        {"default_branch": "trunk"},
                        {"object": {"sha": "base-sha"}},
                        {
                            "sha": "file-sha",
                            "content": base64.b64encode(original.encode()).decode(),
                        },
                        {},
                        {},
                        {"html_url": "pr-url"},
                    ]) as api,
                    mock.patch.object(sync, "github_list", return_value=refs),
                    mock.patch.object(sync, "ensure_fork", return_value="bot/community"),
                    mock.patch.object(sync, "get_maintainers", return_value=["alice", "bob"]),
                    mock.patch.object(Path, "read_text", side_effect=AssertionError("Local read")),
                    mock.patch("sys.argv", [str(SCRIPT), "--create-pr"]),
                    mock.patch("builtins.print"),
                ):
                    sync.main()
                self.assertEqual([
                    mock.call("repos/open-telemetry/community"),
                    mock.call("repos/open-telemetry/community/git/ref/heads/trunk"),
                    mock.call("repos/open-telemetry/community/contents/people.yml?ref=base-sha"),
                ], api.call_args_list[:3])
                branch_call = api.call_args_list[3]
                if existing:
                    self.assertEqual(mock.call(
                        f"repos/bot/community/git/refs/heads/{sync.BRANCH}",
                        "PATCH", {"sha": "base-sha", "force": True},
                    ), branch_call)
                else:
                    self.assertEqual(mock.call(
                        "repos/bot/community/git/refs", "POST",
                        {"ref": f"refs/heads/{sync.BRANCH}", "sha": "base-sha"},
                    ), branch_call)
                endpoint, method, payload = api.call_args_list[4].args
                self.assertEqual("repos/bot/community/contents/people.yml", endpoint)
                self.assertEqual("PUT", method)
                self.assertEqual("file-sha", payload["sha"])
                self.assertEqual(sync.BRANCH, payload["branch"])
                self.assertEqual(
                    {"people": {"alice": {"slackMemberId": "U123"}, "bob": {}}},
                    yaml.safe_load(base64.b64decode(payload["content"])),
                )
                self.assertEqual(mock.call(
                    "repos/open-telemetry/community/pulls", "POST", {
                        "title": sync.PR_TITLE,
                        "body": sync.build_pr_body(["bob"]),
                        "head": f"bot:{sync.BRANCH}",
                        "base": "trunk",
                    },
                ), api.call_args_list[5])

    def test_create_maintainer_pr_without_additions_does_not_write(self):
        with (
            mock.patch.object(sync, "github_api", side_effect=[
                {"default_branch": "main"},
                {"object": {"sha": "base-sha"}},
                {"content": base64.b64encode(b"people:\n  alice: {}\n").decode()},
            ]),
            mock.patch.object(sync, "ensure_fork") as fork,
            mock.patch("builtins.print"),
        ):
            self.assertIsNone(sync.create_maintainer_pr(["Alice"]))
        fork.assert_not_called()

    def test_updates_open_or_reopens_closed_pr(self):
        error = subprocess.CalledProcessError(1, ["gh", "api"])
        for state in ("open", "closed"):
            with self.subTest(existing=state):
                prs = [
                    {"number": 1, "merged_at": "2026-01-01"},
                    {"number": 2, "merged_at": None},
                ]
                responses = [prs] if state == "open" else [[], prs]
                with (
                    mock.patch.object(sync, "github_api", side_effect=[
                        error, {"html_url": "pr-url"},
                    ]) as api,
                    mock.patch.object(sync, "github_list", side_effect=responses) as pulls,
                ):
                    self.assertEqual(
                        "pr-url", sync.create_or_update_pr("bot/community", "main", "body")
                    )
                self.assertEqual(mock.call(
                    "repos/open-telemetry/community/pulls/2", "PATCH",
                    {"title": sync.PR_TITLE, "body": "body", "state": "open"},
                ), api.call_args)
                query = parse_qs(urlsplit(pulls.call_args.args[0]).query)
                self.assertEqual([f"bot:{sync.BRANCH}"], query["head"])
                self.assertEqual(["main"], query["base"])
                self.assertEqual([state], query["state"])

    def test_main_dry_run_and_write(self):
        original = "teams: {}\npeople:\n  alice: {}\n"
        with tempfile.TemporaryDirectory() as directory:
            people_file = Path(directory) / "people.yml"
            body_file = Path(directory) / "body.md"
            for write in (False, True):
                with self.subTest(write=write):
                    people_file.write_text(original, encoding="utf-8")
                    argv = [str(SCRIPT), "--body-file", str(body_file)]
                    if write:
                        argv.append("--write")
                    with (
                        mock.patch.object(sync, "PEOPLE_FILE", people_file),
                        mock.patch.object(sync, "get_maintainers", return_value=["bob"]),
                        mock.patch("sys.argv", argv),
                        mock.patch("builtins.print"),
                    ):
                        sync.main()
                    result = people_file.read_text(encoding="utf-8")
                    if write:
                        self.assertEqual(
                            {"alice": {}, "bob": {}}, yaml.safe_load(result)["people"]
                        )
                    else:
                        self.assertEqual(original, result)
                    self.assertIn("@bob", body_file.read_text(encoding="utf-8"))

    def test_api_failure_does_not_write_files(self):
        with (
            mock.patch.object(sync, "get_maintainers", side_effect=RuntimeError),
            mock.patch.object(Path, "write_text") as write,
            mock.patch("sys.argv", [str(SCRIPT), "--write", "--body-file", "body.md"]),
        ):
            with self.assertRaises(RuntimeError):
                sync.main()
        write.assert_not_called()


if __name__ == "__main__":
    unittest.main()
