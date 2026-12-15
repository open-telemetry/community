# Copyright The OpenTelemetry Authors
# SPDX-License-Identifier: Apache-2.0

import base64
import importlib.util
import json
import subprocess
import tempfile
import traceback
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

    def test_github_failures_include_stderr_and_preserve_exception_type(self):
        for stderr in ("gh: Resource not accessible (HTTP 403)\n", None):
            with self.subTest(stderr=stderr):
                error = subprocess.CalledProcessError(1, ["gh", "api"], stderr=stderr)
                with mock.patch.object(sync.subprocess, "run", side_effect=error):
                    with self.assertRaises(subprocess.CalledProcessError) as raised:
                        sync.github_command(["gh", "api", "endpoint"])
                self.assertIs(error, raised.exception)
                if stderr:
                    self.assertIn(stderr.strip(), "".join(traceback.format_exception(error)))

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
                        {"tree": {"sha": "base-tree"}},
                        {"sha": "updated-tree"},
                        {"sha": "commit-sha"},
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
                api.assert_any_call(
                    "repos/open-telemetry/community/contents/people.yml?ref=base-sha"
                )
                writes = [call for call in api.call_args_list if len(call.args) > 1]
                ref_call = mock.call(
                    f"repos/bot/community/git/refs/heads/{sync.BRANCH}",
                    "PATCH", {"sha": "commit-sha", "force": True},
                ) if existing else mock.call(
                    "repos/bot/community/git/refs", "POST",
                    {"ref": f"refs/heads/{sync.BRANCH}", "sha": "commit-sha"},
                )
                self.assertEqual([
                    mock.call("repos/bot/community/git/trees", "POST", {
                        "base_tree": "base-tree",
                        "tree": [{
                            "path": "people.yml", "mode": "100644",
                            "type": "blob", "content": mock.ANY,
                        }],
                    }),
                    mock.call("repos/bot/community/git/commits", "POST", {
                        "message": sync.PR_TITLE,
                        "tree": "updated-tree", "parents": ["base-sha"],
                    }),
                    ref_call,
                    mock.call("repos/open-telemetry/community/pulls", "POST", {
                        "title": sync.PR_TITLE, "body": sync.build_pr_body(["bob"]),
                        "head": f"bot:{sync.BRANCH}", "base": "trunk",
                    }),
                ], writes)
                self.assertEqual(
                    {"people": {"alice": {"slackMemberId": "U123"}, "bob": {}}},
                    yaml.safe_load(writes[0].args[2]["tree"][0]["content"]),
                )

    def test_commit_failure_does_not_move_branch(self):
        error = subprocess.CalledProcessError(1, ["gh", "api"])
        with (
            mock.patch.object(sync, "github_api", side_effect=[
                {"default_branch": "main"},
                {"object": {"sha": "base-sha"}},
                {"content": base64.b64encode(b"people: {}\n").decode()},
                {"tree": {"sha": "base-tree"}},
                {"sha": "updated-tree"},
                error,
            ]) as api,
            mock.patch.object(sync, "github_list", return_value=[]),
            mock.patch.object(sync, "ensure_fork", return_value="bot/community"),
        ):
            with self.assertRaises(subprocess.CalledProcessError):
                sync.create_maintainer_pr(["alice"])
        writes = [call for call in api.call_args_list if len(call.args) > 1]
        self.assertFalse(any("/git/refs" in call.args[0] for call in writes))

    def test_list_open_prs_filters_owner_branch_and_base(self):
        with mock.patch.object(sync, "github_list", return_value=[]) as pulls:
            self.assertEqual([], sync.list_open_prs("bot", "main"))
        url = urlsplit(pulls.call_args.args[0])
        self.assertEqual("repos/open-telemetry/community/pulls", url.path)
        self.assertEqual({
            "head": [f"bot:{sync.BRANCH}"], "base": ["main"],
            "state": ["open"], "per_page": ["100"],
        }, parse_qs(url.query))

    def test_no_additions_closes_open_prs_without_creating_fork(self):
        for prs in ([], [{"number": 2}]):
            with self.subTest(prs=prs):
                with (
                    mock.patch.object(sync, "github_api", side_effect=[
                        {"default_branch": "main"},
                        {"object": {"sha": "base-sha"}},
                        {"content": base64.b64encode(b"people:\n  alice: {}\n").decode()},
                        {"login": "bot"},
                        {},
                    ]) as api,
                    mock.patch.object(sync, "list_open_prs", return_value=prs) as pulls,
                    mock.patch.object(sync, "ensure_fork") as fork,
                    mock.patch("builtins.print"),
                ):
                    self.assertIsNone(sync.create_maintainer_pr(["Alice"]))
                fork.assert_not_called()
                pulls.assert_called_once_with("bot", "main")
                writes = [call for call in api.call_args_list if len(call.args) > 1]
                self.assertEqual([
                    mock.call("repos/open-telemetry/community/pulls/2", "PATCH", {
                        "state": "closed",
                    }),
                ] if prs else [], writes)

    def test_updates_existing_open_pr(self):
        error = subprocess.CalledProcessError(1, ["gh", "api"])
        with (
            mock.patch.object(sync, "github_api", side_effect=[
                error, {"html_url": "pr-url"},
            ]) as api,
            mock.patch.object(sync, "list_open_prs", return_value=[{"number": 2}]),
        ):
            self.assertEqual(
                "pr-url", sync.create_or_update_pr("bot/community", "main", "body")
            )
        self.assertEqual(mock.call(
            "repos/open-telemetry/community/pulls/2", "PATCH",
            {"title": sync.PR_TITLE, "body": "body"},
        ), api.call_args)

    def test_failed_pr_creation_without_open_pr_raises(self):
        error = subprocess.CalledProcessError(1, ["gh", "api"])
        with (
            mock.patch.object(sync, "github_api", side_effect=error),
            mock.patch.object(sync, "list_open_prs", return_value=[]),
        ):
            with self.assertRaises(subprocess.CalledProcessError) as raised:
                sync.create_or_update_pr("bot/community", "main", "body")
        self.assertIs(error, raised.exception)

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
