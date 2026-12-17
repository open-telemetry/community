# Copyright The OpenTelemetry Authors
# SPDX-License-Identifier: Apache-2.0

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SCRIPT = Path(__file__).parents[1] / "create-github-comments.py"
SPEC = importlib.util.spec_from_file_location("create_github_comments", SCRIPT)
comments = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(comments)

ISSUE = "https://github.com/open-telemetry/community/issues/1173"


def comment(cid, login, handles):
    body = comments.HEADER + "\n\n" + "\n".join(f"* @{h}" for h in handles)
    return {"id": cid, "user": {"login": login}, "body": body}


class VoterCommentTest(unittest.TestCase):
    def test_header_alone_does_not_make_a_comment_ours(self):
        ours = comment(1, "otelbot", ["alice"])
        theirs = comment(2, "outsider", ["alice"])

        self.assertTrue(comments.has_voter_header(theirs["body"]))
        self.assertTrue(comments.is_voter_comment(ours, "otelbot"))
        self.assertFalse(comments.is_voter_comment(theirs, "otelbot"))

    def test_author_match_ignores_case(self):
        self.assertTrue(
            comments.is_voter_comment(comment(1, "OtelBot", ["alice"]), "otelbot")
        )

    def test_conversation_comment_is_not_a_voter_comment(self):
        chatter = {"id": 3, "user": {"login": "otelbot"}, "body": "> " + comments.HEADER}
        self.assertFalse(comments.is_voter_comment(chatter, "otelbot"))


class ForgedCommentTest(unittest.TestCase):
    """A comment someone else posted must not drive the reconciliation."""

    def setUp(self):
        self.calls = []
        self.all_comments = [
            comment(111, "outsider", ["alice", "bob", "stale-one"]),
            comment(222, "otelbot", ["carol"]),
        ]

    def run_main(self, voters):
        with tempfile.TemporaryDirectory() as tmp:
            roll = Path(tmp) / "voters-roll.csv"
            roll.write_text("".join(f"{v}\n" for v in voters), encoding="utf-8")
            with mock.patch.object(comments, "VOTERS_ROLL_PATH", str(roll)), \
                    mock.patch.object(comments, "gh_login", return_value="otelbot"), \
                    mock.patch.object(
                        comments, "gh_paginate_list", return_value=self.all_comments
                    ), \
                    mock.patch.object(
                        comments, "gh_run",
                        side_effect=lambda a, input_text=None: self.calls.append(
                            (a, input_text)
                        ),
                    ), \
                    mock.patch(
                        "sys.argv",
                        ["create-github-comments.py", "-i", ISSUE, "-d", "false"],
                    ):
                comments.main()

    def invited(self):
        return {
            handle
            for args, body in self.calls
            if args[0] == "issue"
            for handle in comments.extract_mentions(body)
        }

    def test_forged_comment_does_not_suppress_invitations(self):
        self.run_main(["alice", "bob", "carol"])
        self.assertEqual({"alice", "bob"}, self.invited())

    def test_forged_comment_is_never_edited_or_deleted(self):
        self.run_main(["alice", "bob", "carol"])
        touched = [args[3] for args, _ in self.calls if args[0] == "api"]
        self.assertEqual([], touched)


class LoginTest(unittest.TestCase):
    def test_login_comes_from_the_authenticated_user(self):
        with mock.patch.object(comments.subprocess, "run") as run:
            run.return_value.stdout = "otelbot\n"
            self.assertEqual("otelbot", comments.gh_login())
        self.assertEqual(
            ["gh", "api", "user", "--jq", ".login"], run.call_args.args[0]
        )


if __name__ == "__main__":
    unittest.main()
