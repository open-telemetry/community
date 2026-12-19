# Copyright The OpenTelemetry Authors
# SPDX-License-Identifier: Apache-2.0

import importlib.util
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import requests

SCRIPT = Path(__file__).parents[1] / "generate-voters-roll.py"


class Response:
    def __init__(self, status_code=200, payload=None):
        self.status_code = status_code
        self._payload = payload if payload is not None else {}

    def json(self):
        return self._payload

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"HTTP {self.status_code}")


def load_script():
    """Import the script with its module-level run stubbed out to nothing."""
    directory = tempfile.TemporaryDirectory()
    os.environ["VOTERS_ROLL_PATH"] = str(Path(directory.name) / "voters-roll.csv")
    spec = importlib.util.spec_from_file_location("generate_voters_roll", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    with (
        mock.patch.object(
            requests, "post",
            return_value=Response(payload={"results": {"A": {"frames": []}}}),
        ),
        mock.patch.object(
            requests, "get",
            return_value=Response(
                payload={"data": [], "meta": {"offset": 0, "limit": 1, "total": 0}}
            ),
        ),
        mock.patch("builtins.print"),
    ):
        spec.loader.exec_module(module)
    module._tempdir = directory
    return module


voters = load_script()


class GetGitHubLoginTest(unittest.TestCase):
    def setUp(self):
        patcher = mock.patch.object(voters.time, "sleep")
        patcher.start()
        self.addCleanup(patcher.stop)
        printer = mock.patch("builtins.print")
        printer.start()
        self.addCleanup(printer.stop)

    def test_skips_handles_that_cannot_be_a_github_username(self):
        handles = [
            "../orgs/open-telemetry",  # resolves to the org account
            "alice/followers",         # resolves to a list, not a user
            "alice?per_page=1",        # query string on the user endpoint
            "alice#fragment",
            "..",
            "alice bob",
            "",
            "a" * 40,
        ]
        for handle in handles:
            with self.subTest(handle=handle):
                with mock.patch.object(requests, "get") as get:
                    self.assertIsNone(voters.get_github_login(handle))
                get.assert_not_called()

    def test_resolves_a_username_through_the_users_endpoint(self):
        with mock.patch.object(
            requests, "get", return_value=Response(payload={"login": "Alice-1"})
        ) as get:
            self.assertEqual("Alice-1", voters.get_github_login("alice-1"))
        self.assertEqual(
            "https://api.github.com/users/alice-1", get.call_args.args[0]
        )

    def test_resolve_lfx_handle_falls_through_to_the_next_handle(self):
        with mock.patch.object(
            requests, "get", return_value=Response(payload={"login": "alice"})
        ) as get:
            self.assertEqual(
                "alice",
                voters.resolve_lfx_handle(["../orgs/open-telemetry", "alice"]),
            )
        self.assertEqual(
            ["https://api.github.com/users/alice"],
            [call.args[0] for call in get.call_args_list],
        )

    def test_merge_lfx_contributors_skips_a_traversing_handle(self):
        rows = []
        contributor = {
            "contributions": 60,
            "githubHandleArray": ["../orgs/open-telemetry"],
        }
        with mock.patch.object(requests, "get") as get:
            voters.merge_lfx_contributors(rows, [contributor])
        get.assert_not_called()
        self.assertEqual([], rows)


if __name__ == "__main__":
    unittest.main()
