# Copyright The OpenTelemetry Authors
# SPDX-License-Identifier: Apache-2.0

import importlib.util
import json
import os
import unittest
from pathlib import Path
from unittest import mock


os.environ.setdefault("GITHUB_TOKEN", "test-token")
SCRIPT = Path(__file__).parents[1] / "move-to-emeritus.py"
SPEC = importlib.util.spec_from_file_location("move_to_emeritus", SCRIPT)
emeritus = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(emeritus)


class EmeritusDocumentTest(unittest.TestCase):
    def setUp(self):
        self.user_info = {
            "alice": {
                "role": "Maintainer",
                "roles": {"Maintainer"},
                "teams": ["example-maintainers"],
            }
        }

    def test_detects_active_member_in_contributing(self):
        readme = "# Example\n\n## License\n"
        contributing = (
            "# Contributing\n\n## Maintainers\n\n"
            "- [Alice Example](https://github.com/alice), Example Corp\n"
        )

        self.assertFalse(emeritus._has_active_member(readme, self.user_info))
        self.assertTrue(
            emeritus._has_active_member(contributing, self.user_info)
        )

    @mock.patch.object(emeritus, "fetch_repo_file")
    @mock.patch.object(emeritus, "fetch_readme")
    def test_falls_back_to_contributing(self, fetch_readme, fetch_repo_file):
        readme = ("# Example\n\n## License\n", "readme-sha", "README.md")
        contributing = (
            "# Contributing\n\n## Maintainers\n\n"
            "- [Alice Example](https://github.com/alice), Example Corp\n",
            "contributing-sha",
            "CONTRIBUTING.md",
        )
        fetch_readme.return_value = readme
        fetch_repo_file.return_value = contributing

        result = emeritus._find_membership_document("example", self.user_info)

        self.assertEqual(contributing, result)
        fetch_repo_file.assert_called_once_with("example", "CONTRIBUTING.md")

    @mock.patch.object(emeritus, "fetch_repo_file")
    @mock.patch.object(emeritus, "fetch_readme")
    def test_falls_back_to_contributing_without_readme(
        self, fetch_readme, fetch_repo_file
    ):
        contributing = (
            "# Contributing\n\n## Maintainers\n\n"
            "- [Alice Example](https://github.com/alice), Example Corp\n",
            "contributing-sha",
            "CONTRIBUTING.md",
        )
        fetch_readme.return_value = None
        fetch_repo_file.return_value = contributing

        result = emeritus._find_membership_document("example", self.user_info)

        self.assertEqual(contributing, result)

    @mock.patch.object(emeritus, "fetch_repo_file")
    @mock.patch.object(emeritus, "fetch_readme")
    def test_keeps_contributing_for_emeritus_follow_up(
        self, fetch_readme, fetch_repo_file
    ):
        readme = ("# Example\n\n## License\n", "readme-sha", "README.md")
        contributing = (
            "# Contributing\n\n## Emeritus\n\n"
            "- [Alice Example](https://github.com/alice), Maintainer\n",
            "contributing-sha",
            "CONTRIBUTING.md",
        )
        fetch_readme.return_value = readme
        fetch_repo_file.return_value = contributing

        result = emeritus._find_membership_document("example", self.user_info)

        self.assertEqual(contributing, result)

    @mock.patch.object(emeritus, "fetch_repo_file")
    @mock.patch.object(emeritus, "fetch_readme")
    def test_keeps_readme_when_it_has_active_members(
        self, fetch_readme, fetch_repo_file
    ):
        readme = (
            "# Example\n\n## Maintainers\n\n"
            "- [Alice Example](https://github.com/alice), Example Corp\n",
            "readme-sha",
            "README.md",
        )
        fetch_readme.return_value = readme

        result = emeritus._find_membership_document("example", self.user_info)

        self.assertEqual(readme, result)
        fetch_repo_file.assert_not_called()

    def test_moves_active_member_and_preserves_display_name(self):
        document = (
            "# Contributing\n\n## Maintainers\n\n"
            "- [Alice Example](https://github.com/alice), Example Corp\n\n"
            "## Emeritus\n\n"
            "- [Bob Example](https://github.com/bob), Approver\n"
        )

        result, changes, missing = emeritus._apply_emeritus_changes(
            document, self.user_info
        )

        self.assertNotIn("Example Corp", result)
        self.assertIn(
            "- [Alice Example](https://github.com/alice), Maintainer", result
        )
        self.assertEqual(
            [("alice", "Maintainer", ["example-maintainers"])], changes
        )
        self.assertEqual([], missing)

    @mock.patch.object(emeritus, "_get_display_name")
    def test_preserves_name_with_unusual_trailing_text(self, get_display_name):
        document = (
            "# Example\n\n## Maintainers\n\n"
            "- [Alice Example](https://github.com/alice) — team lead\n"
        )

        self.assertTrue(emeritus._has_active_member(document, self.user_info))
        result, changes, missing = emeritus._apply_emeritus_changes(
            document, self.user_info
        )

        self.assertIn(
            "- [Alice Example](https://github.com/alice), Maintainer", result
        )
        self.assertEqual(1, result.count("https://github.com/alice"))
        self.assertEqual(1, len(changes))
        self.assertEqual([], missing)
        get_display_name.assert_not_called()

    @mock.patch.object(emeritus, "_get_display_name")
    def test_preserves_name_with_mixed_case_profile_url(self, get_display_name):
        document = (
            "# Example\n\n## Maintainers\n\n"
            "- [Alice Example](HTTPS://GitHub.com/Alice), Example Corp\n"
        )

        self.assertTrue(emeritus._has_active_member(document, self.user_info))
        result, changes, missing = emeritus._apply_emeritus_changes(
            document, self.user_info
        )

        self.assertNotIn("Example Corp", result)
        self.assertIn(
            "- [Alice Example](https://github.com/alice), Maintainer", result
        )
        self.assertEqual(
            [("alice", "Maintainer", ["example-maintainers"])], changes
        )
        self.assertEqual([], missing)
        get_display_name.assert_not_called()

    def test_keeps_existing_follow_up_issue_behavior(self):
        document = (
            "# Example\n\n## Emeritus\n\n"
            "- [Alice Example](https://github.com/alice), Maintainer\n"
        )

        result, changes, missing = emeritus._apply_emeritus_changes(
            document, self.user_info
        )

        self.assertEqual(document, result)
        self.assertEqual(
            [("alice", "Maintainer", ["example-maintainers"])], changes
        )
        self.assertEqual([], missing)

    def test_does_not_add_member_missing_from_active_roles(self):
        document = "# Example\n\n## License\n"

        result, changes, missing = emeritus._apply_emeritus_changes(
            document, self.user_info
        )

        self.assertEqual(document, result)
        self.assertEqual([], changes)
        self.assertEqual(["alice"], missing)

    @mock.patch.object(emeritus, "_create_followup_issue")
    @mock.patch.object(emeritus, "fetch_repo_file")
    @mock.patch.object(emeritus, "fetch_readme")
    def test_creates_follow_up_for_emeritus_formatting_variants(
        self, fetch_readme, fetch_repo_file, create_followup_issue
    ):
        entries = (
            "- [Alice Example](https://github.com/alice/), Maintainer",
            "| [Alice Example](https://github.com/alice) | Maintainer |",
            "| [Alice Example](HTTPS://GitHub.com/Alice/) | Maintainer |",
        )
        report = {"example": [("alice", "example-maintainers", "Maintainer")]}
        for entry in entries:
            for path in ("README.md", "CONTRIBUTING.md"):
                with self.subTest(entry=entry, path=path):
                    document = "# Example\n\n## Emeritus\n\n" + entry + "\n"
                    membership = (document, "sha", path)
                    other = ("# Example\n", "other-sha", "README.md")
                    fetch_readme.return_value = (
                        membership if path == "README.md" else other
                    )
                    fetch_repo_file.return_value = (
                        membership if path == "CONTRIBUTING.md" else None
                    )
                    create_followup_issue.reset_mock()

                    result, changes, missing = emeritus._apply_emeritus_changes(
                        document, self.user_info
                    )
                    self.assertEqual(document, result)
                    self.assertEqual([], missing)

                    with mock.patch("builtins.print"):
                        emeritus.create_emeritus_prs(report, {}, "2026-01-01")

                    create_followup_issue.assert_called_once_with(
                        "example", changes, security_notes=None
                    )
                    self.assertEqual(
                        [("alice", "Maintainer", ["example-maintainers"])], changes
                    )

    def test_emeritus_check_matches_only_target_profile_in_section(self):
        document = (
            "# Example\n\n## Maintainers\n\n"
            "- [Alice Example](https://github.com/alice)\n\n"
            "## Emeritus\n\n"
            "| [Other Alice](https://github.com/alice-other/) | Maintainer |\n"
        )

        self.assertFalse(emeritus._has_emeritus_member(document, self.user_info))


class SecurityInsightsTest(unittest.TestCase):
    SI_V2 = (
        "header:\n"
        "  schema-version: 2.0.0\n"
        "project:\n"
        "  administrators:\n"
        "    - name: Alice Example\n"
        "      affiliation: Example Corp\n"
        "      social: https://github.com/alice\n"
        "      primary: true\n"
        "    - name: Bob Example\n"
        "      affiliation: Example Corp\n"
        "      social: https://github.com/bob\n"
        "      primary: false\n"
        "repository:\n"
        "  core-team:\n"
        "    - name: Alice Example\n"
        "      affiliation: Example Corp\n"
        "      social: https://github.com/alice\n"
        "      primary: true\n"
        "    - name: Carol Example\n"
        "      affiliation: Example Corp\n"
        "      social: https://github.com/carol\n"
        "      primary: false\n"
    )

    def test_remove_v2_drops_all_matching_entries(self):
        result, _ = emeritus._remove_security_insights_entry_v2(self.SI_V2, "alice")

        self.assertNotIn("github.com/alice\n", result)
        # Alice appeared in both administrators and core-team — both gone.
        self.assertEqual(0, result.count("github.com/alice"))
        # Other entries untouched.
        self.assertIn("github.com/bob", result)
        self.assertIn("github.com/carol", result)
        # Surrounding YAML structure preserved.
        self.assertIn("administrators:", result)
        self.assertIn("core-team:", result)

    def test_remove_v2_case_insensitive_url(self):
        doc = self.SI_V2.replace(
            "social: https://github.com/alice",
            "social: HTTPS://GitHub.com/Alice",
        )
        result, _ = emeritus._remove_security_insights_entry_v2(doc, "alice")

        self.assertNotIn("Alice", result.split("administrators:")[-1].split("repository:")[0])

    def test_remove_v2_missing_user_is_noop(self):
        result, changed = emeritus._remove_security_insights_entry_v2(
            self.SI_V2, "mallory"
        )

        self.assertEqual(self.SI_V2, result)
        self.assertFalse(changed)

    def test_update_reports_unresolved_users(self):
        # `dave` is nowhere in the file → removal is a no-op → unresolved stays empty.
        new_content, unresolved = emeritus._update_security_insights(
            self.SI_V2, ["dave"]
        )
        self.assertEqual(self.SI_V2, new_content)
        self.assertEqual([], unresolved)

    def test_update_flags_user_still_present_after_removal(self):
        # If the user URL appears in a format our regex doesn't recognise (e.g. a
        # free-text comment), we should flag them as unresolved.
        doc = (
            "header:\n"
            "  schema-version: 2.0.0\n"
            "project:\n"
            "  comment: see https://github.com/alice for history\n"
        )
        _, unresolved = emeritus._update_security_insights(doc, ["alice"])
        self.assertEqual(["alice"], unresolved)

    @mock.patch.object(emeritus, "fetch_repo_file")
    def test_fetch_requires_schema_version_header(self, fetch_repo_file):
        # A file at the same path without a schema-version header is skipped so
        # we never mutate an unrelated file sitting there.
        fetch_repo_file.return_value = ("# just a readme\n", "sha", ".github/security-insights.yml")

        self.assertIsNone(emeritus._fetch_security_insights("example"))

    @mock.patch.object(emeritus, "fetch_repo_file")
    def test_fetch_requires_schema_version_2(self, fetch_repo_file):
        # A schema 1.0.0 file is skipped — we only support v2.
        v1_doc = (
            "header:\n"
            '  schema-version: "1.0.0"\n'
            "project-lifecycle:\n"
            "  core-maintainers:\n"
            "    - https://github.com/alice\n"
        )
        fetch_repo_file.return_value = (v1_doc, "sha", ".github/security-insights.yml")

        self.assertIsNone(emeritus._fetch_security_insights("example"))

    @mock.patch.object(emeritus, "fetch_repo_file")
    def test_fetch_returns_v2_file(self, fetch_repo_file):
        fetch_repo_file.return_value = (
            self.SI_V2, "sha", ".github/security-insights.yml",
        )

        result = emeritus._fetch_security_insights("example")
        self.assertIsNotNone(result)
        content, sha, path = result
        self.assertEqual(sha, "sha")
        self.assertEqual(path, ".github/security-insights.yml")

    @mock.patch.object(emeritus, "fetch_repo_file")
    def test_fetch_falls_back_to_root_v2_file(self, fetch_repo_file):
        root_file = (self.SI_V2, "root-sha", "SECURITY-INSIGHTS.yml")
        for github_file in (
            None,
            ('header:\n  schema-version: "1.0.0"\n', "sha", ".github/security-insights.yml"),
        ):
            with self.subTest(github_file=github_file):
                fetch_repo_file.reset_mock()
                fetch_repo_file.side_effect = [github_file, root_file]

                self.assertEqual(root_file, emeritus._fetch_security_insights("example"))
                self.assertEqual(
                    [
                        mock.call("example", ".github/security-insights.yml"),
                        mock.call("example", "SECURITY-INSIGHTS.yml"),
                    ],
                    fetch_repo_file.call_args_list,
                )

    @mock.patch.object(emeritus, "fetch_repo_file")
    def test_fetch_skips_root_v1_file(self, fetch_repo_file):
        fetch_repo_file.side_effect = [
            None,
            ('header:\n  schema-version: "1.0.0"\n', "sha", "SECURITY-INSIGHTS.yml"),
        ]

        self.assertIsNone(emeritus._fetch_security_insights("example"))

    def test_v2_leaves_standalone_mapping_contact_intact(self):
        """A `social:` field in a non-list mapping (e.g. vulnerability-reporting
        contact) must not be deleted, and the backward scan must not cross
        mapping boundaries into a preceding list item.
        """
        doc = (
            "header:\n"
            "  schema-version: 2.0.0\n"
            "project:\n"
            "  administrators:\n"
            "    - name: Bob Example\n"
            "      affiliation: Example Corp\n"
            "      social: https://github.com/bob\n"
            "      primary: true\n"
            "  vulnerability-reporting:\n"
            "    contact:\n"
            "      name: Alice Example\n"
            "      social: https://github.com/alice\n"
            "      primary: true\n"
        )

        result, changed = emeritus._remove_security_insights_entry_v2(doc, "alice")

        # Alice's standalone mapping isn't a list item — leave it untouched.
        self.assertFalse(changed)
        self.assertEqual(doc, result)
        # Bob (in administrators) must still be present.
        self.assertIn("name: Bob Example", result)
        self.assertIn("https://github.com/bob", result)

    def test_v2_deletes_full_item_despite_shallow_comment(self):
        """A comment at or shallower than the item's indent between fields
        must not end the item early — the whole item (fields + comment) is
        removed, no field is orphaned.
        """
        doc = (
            "header:\n"
            "  schema-version: 2.0.0\n"
            "project:\n"
            "  administrators:\n"
            "    - name: Alice Example\n"
            "      affiliation: Example Corp\n"
            "      social: https://github.com/alice\n"
            "# a column-0 comment inside Alice's item\n"
            "      primary: true\n"
            "    - name: Bob Example\n"
            "      affiliation: Example Corp\n"
            "      social: https://github.com/bob\n"
            "      primary: false\n"
        )

        result, changed = emeritus._remove_security_insights_entry_v2(doc, "alice")

        self.assertTrue(changed)
        # Alice's whole item (including primary: true) is gone, nothing orphaned.
        self.assertNotIn("Alice Example", result)
        self.assertNotIn("github.com/alice", result)
        self.assertNotIn("primary: true", result)
        # The stray comment goes with Alice's block (safer than orphaning it).
        self.assertNotIn("# a column-0 comment", result)
        # Bob survives intact and is still parseable (primary: false on its own line).
        self.assertIn("name: Bob Example", result)
        self.assertIn("primary: false", result)

    def test_v2_required_list_guard_tolerates_inline_comment_on_key(self):
        """`administrators: # owners` should still be recognised as the parent
        key so the empty-list guard fires for a sole administrator.
        """
        doc = (
            "header:\n"
            "  schema-version: 2.0.0\n"
            "project:\n"
            "  administrators: # owners of this project\n"
            "    - name: Alice Example\n"
            "      affiliation: Example Corp\n"
            "      social: https://github.com/alice\n"
            "      primary: true\n"
        )

        result, changed = emeritus._remove_security_insights_entry_v2(doc, "alice")

        self.assertFalse(changed)
        self.assertIn("https://github.com/alice", result)

    def test_v2_required_list_guard_tolerates_crlf(self):
        """A file with CRLF line endings must still trigger the empty-list
        guard when removing the sole administrator.
        """
        doc = (
            "header:\r\n"
            "  schema-version: 2.0.0\r\n"
            "project:\r\n"
            "  administrators:\r\n"
            "    - name: Alice Example\r\n"
            "      affiliation: Example Corp\r\n"
            "      social: https://github.com/alice\r\n"
            "      primary: true\r\n"
        )

        result, changed = emeritus._remove_security_insights_entry_v2(doc, "alice")

        self.assertFalse(changed)
        self.assertIn("https://github.com/alice", result)

    def test_v2_required_list_guard_tolerates_indentless_sequence(self):
        """An indentless sequence (items at the same indent as the parent key)
        must still be recognised so the empty-list guard fires.
        """
        doc = (
            "header:\n"
            "  schema-version: 2.0.0\n"
            "administrators:\n"
            "- name: Alice Example\n"
            "  affiliation: Example Corp\n"
            "  social: https://github.com/alice\n"
            "  primary: true\n"
        )

        result, changed = emeritus._remove_security_insights_entry_v2(doc, "alice")

        self.assertFalse(changed)
        self.assertIn("https://github.com/alice", result)

    def test_v2_counts_actual_parent_instead_of_example_in_block_scalar(self):
        doc = (
            "header:\n"
            "  schema-version: 2.0.0\n"
            "  comment: |\n"
            "    Example:\n"
            "      core-team:\n"
            "        - name: Example One\n"
            "        - name: Example Two\n"
            "repository:\n"
            "  core-team:\n"
            "    - name: Alice Example\n"
            "      social: https://github.com/alice\n"
            "      primary: true\n"
        )

        result, unresolved = emeritus._update_security_insights(doc, ["alice"])

        self.assertEqual(doc, result)
        self.assertEqual(["alice"], unresolved)

    def test_v2_keeps_final_entry_in_optional_quoted_or_anchored_list(self):
        for parent in ("champions:", '"core-team":', "core-team: &owners"):
            with self.subTest(parent=parent):
                doc = (
                    "header:\n"
                    "  schema-version: 2.0.0\n"
                    "repository:\n"
                    f"  {parent}\n"
                    "    - name: Alice Example\n"
                    "      social: https://github.com/alice\n"
                )

                result, unresolved = emeritus._update_security_insights(doc, ["alice"])

                self.assertEqual(doc, result)
                self.assertEqual(["alice"], unresolved)

    @mock.patch.object(emeritus, "_count_list_items", return_value=0)
    def test_v2_keeps_entries_when_list_size_is_unknown(self, count_list_items):
        result, unresolved = emeritus._update_security_insights(self.SI_V2, ["alice"])

        self.assertEqual(self.SI_V2, result)
        self.assertEqual(["alice"], unresolved)

    def test_unresolved_check_excludes_hyphenated_handles(self):
        """Removing `alice` must not flag her as unresolved when the file
        contains an unrelated `alice-other` handle.
        """
        doc = (
            "header:\n"
            "  schema-version: 2.0.0\n"
            "  last-updated: '2026-01-01'\n"
            "project:\n"
            "  administrators:\n"
            "    - name: Alice Example\n"
            "      affiliation: Example Corp\n"
            "      social: https://github.com/alice\n"
            "      primary: true\n"
            "    - name: Alice Other\n"
            "      affiliation: Other Corp\n"
            "      social: https://github.com/alice-other\n"
            "      primary: false\n"
        )

        new_content, unresolved = emeritus._update_security_insights(
            doc, ["alice"], today_iso="2026-11-30"
        )

        # Alice was removed.
        self.assertNotIn("Alice Example", new_content)
        # alice-other survived.
        self.assertIn("github.com/alice-other", new_content)
        # Alice is not reported as unresolved despite alice-other being present.
        self.assertEqual([], unresolved)

    def test_update_refreshes_last_updated_on_change(self):
        """When an entry is removed, `last-updated:` is set to today's date,
        preserving quote style. `last-reviewed:` is left untouched.
        """
        doc = (
            "header:\n"
            "  schema-version: 2.0.0\n"
            "  last-reviewed: '2026-01-01'\n"
            "  last-updated: '2026-01-01'\n"
            "project:\n"
            "  administrators:\n"
            "    - name: Alice Example\n"
            "      affiliation: Example Corp\n"
            "      social: https://github.com/alice\n"
            "      primary: true\n"
            "    - name: Bob Example\n"
            "      affiliation: Example Corp\n"
            "      social: https://github.com/bob\n"
            "      primary: false\n"
        )

        new_content, _ = emeritus._update_security_insights(
            doc, ["alice"], today_iso="2026-11-30"
        )

        self.assertIn("last-updated: '2026-11-30'", new_content)
        # last-reviewed stays — this automation is not a review.
        self.assertIn("last-reviewed: '2026-01-01'", new_content)

    def test_update_leaves_last_updated_alone_when_no_change(self):
        """When nothing is removed, `last-updated:` is NOT touched."""
        doc = (
            "header:\n"
            "  schema-version: 2.0.0\n"
            "  last-updated: '2026-01-01'\n"
            "project:\n"
            "  administrators:\n"
            "    - name: Bob Example\n"
            "      affiliation: Example Corp\n"
            "      social: https://github.com/bob\n"
            "      primary: false\n"
        )

        new_content, _ = emeritus._update_security_insights(
            doc, ["alice"], today_iso="2026-11-30"
        )

        self.assertEqual(doc, new_content)

    def test_touch_last_updated_preserves_double_quotes(self):
        """Quote style is preserved on the `last-updated:` value."""
        doc = (
            "header:\n"
            '  last-updated: "2026-01-01"\n'
        )
        result = emeritus._touch_last_updated(doc, today_iso="2026-11-30")
        self.assertIn('last-updated: "2026-11-30"', result)

    def test_touch_last_updated_preserves_unquoted(self):
        """An unquoted `last-updated:` value stays unquoted after update."""
        doc = (
            "header:\n"
            "  last-updated: 2026-01-01\n"
        )
        result = emeritus._touch_last_updated(doc, today_iso="2026-11-30")
        self.assertIn("last-updated: 2026-11-30\n", result)
        self.assertNotIn("'2026-11-30'", result)
        self.assertNotIn('"2026-11-30"', result)

    def test_v2_keeps_entry_when_removal_would_empty_required_list(self):
        """If Alice is the only administrator, removing her would leave
        `administrators:` as a null value and violate the upstream schema.
        Keep the entry and expect the caller to surface Alice as unresolved.
        """
        doc = (
            "header:\n"
            "  schema-version: 2.0.0\n"
            "project:\n"
            "  administrators:\n"
            "    - name: Alice Example\n"
            "      affiliation: Example Corp\n"
            "      social: https://github.com/alice\n"
            "      primary: true\n"
            "repository:\n"
            "  core-team:\n"
            "    - name: Alice Example\n"
            "      affiliation: Example Corp\n"
            "      social: https://github.com/alice\n"
            "      primary: true\n"
            "    - name: Bob Example\n"
            "      affiliation: Example Corp\n"
            "      social: https://github.com/bob\n"
            "      primary: false\n"
        )

        result, changed = emeritus._remove_security_insights_entry_v2(doc, "alice")

        # Alice remains in administrators (would have emptied the required list),
        # but was removed from core-team (Bob remains).
        self.assertTrue(changed)
        # Alice is still in the file (administrators entry preserved).
        self.assertIn("https://github.com/alice", result)
        # But core-team's Alice entry is gone (only one Alice occurrence left).
        self.assertEqual(1, result.count("https://github.com/alice"))
        # Bob survives in core-team.
        self.assertIn("https://github.com/bob", result)

        # The caller-visible behaviour: unresolved list flags Alice because her
        # URL still appears in the file after the sweep.
        _, unresolved = emeritus._update_security_insights(
            doc, ["alice"]
        )
        self.assertEqual(["alice"], unresolved)

    def test_v2_ignores_social_match_inside_block_scalar(self):
        """A `social: https://github.com/alice` sitting inside a block scalar
        (documentation, not a roster) must not drive deletion of the enclosing
        sample. The real file has no live Alice entry → no change, no match.
        """
        doc = (
            "header:\n"
            "  schema-version: 2.0.0\n"
            "  comment: |\n"
            "    Example core-team:\n"
            "      - name: Alice Example\n"
            "        social: https://github.com/alice\n"
            "      - name: Bob Example\n"
            "        social: https://github.com/bob\n"
            "project:\n"
            "  administrators:\n"
            "    - name: Carol Example\n"
            "      affiliation: Example Corp\n"
            "      social: https://github.com/carol\n"
            "      primary: true\n"
            "    - name: Dave Example\n"
            "      affiliation: Example Corp\n"
            "      social: https://github.com/dave\n"
            "      primary: false\n"
        )

        result, changed = emeritus._remove_security_insights_entry_v2(doc, "alice")

        self.assertFalse(changed)
        self.assertEqual(doc, result)
        # The block-scalar sample is preserved verbatim.
        self.assertIn("- name: Alice Example", result)
        self.assertIn("- name: Bob Example", result)

    def test_v2_keeps_entry_defining_anchor_referenced_elsewhere(self):
        """Removing an entry declared as `- &alice` would leave any later
        `*alice` alias dangling. Fail closed so the unresolved-user warning
        surfaces it.
        """
        doc = (
            "header:\n"
            "  schema-version: 2.0.0\n"
            "project:\n"
            "  administrators:\n"
            "    - &alice\n"
            "      name: Alice Example\n"
            "      affiliation: Example Corp\n"
            "      social: https://github.com/alice\n"
            "      primary: true\n"
            "    - name: Bob Example\n"
            "      affiliation: Example Corp\n"
            "      social: https://github.com/bob\n"
            "      primary: false\n"
            "  vulnerability-reporting:\n"
            "    contacts:\n"
            "      - *alice\n"
        )

        result, changed = emeritus._remove_security_insights_entry_v2(doc, "alice")

        # Alice is kept (would orphan *alice), file unchanged.
        self.assertFalse(changed)
        self.assertEqual(doc, result)

        # Caller sees Alice flagged as unresolved.
        _, unresolved = emeritus._update_security_insights(doc, ["alice"])
        self.assertEqual(["alice"], unresolved)

    def test_v2_removes_entry_with_anchor_that_has_no_alias(self):
        """An anchor defined but never referenced is safe to remove — nothing
        would be left dangling.
        """
        doc = (
            "header:\n"
            "  schema-version: 2.0.0\n"
            "project:\n"
            "  administrators:\n"
            "    - &alice\n"
            "      name: Alice Example\n"
            "      affiliation: Example Corp\n"
            "      social: https://github.com/alice\n"
            "      primary: true\n"
            "    - name: Bob Example\n"
            "      affiliation: Example Corp\n"
            "      social: https://github.com/bob\n"
            "      primary: false\n"
        )

        result, changed = emeritus._remove_security_insights_entry_v2(doc, "alice")

        self.assertTrue(changed)
        self.assertNotIn("github.com/alice", result)
        self.assertIn("github.com/bob", result)

    def test_has_contact_entries_without_social_ignores_block_scalar(self):
        """`- name:` sitting inside a block scalar is documentation, not a
        live contact entry — it must not trigger the missing-social warning.
        """
        doc = (
            "header:\n"
            "  schema-version: 2.0.0\n"
            "  comment: |\n"
            "    Example contact format:\n"
            "      - name: Example Person\n"
            "        affiliation: Example Corp\n"
            "project:\n"
            "  administrators:\n"
            "    - name: Alice Example\n"
            "      affiliation: Example Corp\n"
            "      social: https://github.com/alice\n"
            "      primary: true\n"
        )

        self.assertFalse(emeritus._has_contact_entries_without_social(doc))


class CreateEmeritusPrsSecurityInsightsTest(unittest.TestCase):
    """Integration tests for `create_emeritus_prs` with a security-insights
    file in the picture. Covers:
      - a PR is opened even when only security-insights.yml changes,
      - both files get a commit when both the membership doc AND
        security-insights.yml change,
      - a follow-up issue path still runs when neither file changes,
      - the `[!WARNING]` note for repos with contact entries missing
        `social:` URLs reaches the PR / issue body,
      - the `[!WARNING]` note for a removal that took out the entry marked
        `primary: true` reaches the PR body.
    """

    README_WITH_ALICE_ACTIVE = (
        "# Example\n"
        "\n"
        "## Maintainers\n"
        "\n"
        "- [Alice Example](https://github.com/alice), Example Corp\n"
    )
    README_ALREADY_EMERITUS = (
        "# Example\n"
        "\n"
        "## Emeritus\n"
        "\n"
        "- [Alice Example](https://github.com/alice), Maintainer\n"
    )
    SI_V2_WITH_ALICE_AND_BOB = (
        "header:\n"
        "  schema-version: 2.0.0\n"
        "  last-updated: '2026-01-01'\n"
        "project:\n"
        "  administrators:\n"
        "    - name: Alice Example\n"
        "      affiliation: Example Corp\n"
        "      social: https://github.com/alice\n"
        "      primary: true\n"
        "    - name: Bob Example\n"
        "      affiliation: Example Corp\n"
        "      social: https://github.com/bob\n"
        "      primary: false\n"
    )
    REPORT = {"example": [("alice", "example-maintainers", "Maintainer")]}

    def _run_with_mocks(
        self, readme_tuple, security_tuple=None, existing_issue=False,
    ):
        """Run create_emeritus_prs with fully mocked GitHub I/O.

        Returns a dict of the writes it attempted:
            {
                "update_file": [(path, content, message), ...],
                "pr_body": <str or None>,
                "followup_body": <str or None>,
            }
        """
        update_file_calls = []
        pr_captured = {}
        followup_captured = {}

        def fake_update_file(owner, repo, path, content, sha, branch, message):
            update_file_calls.append((path, content, message))

        def fake_request(method, url, data=None):
            response = mock.Mock()
            response.headers = {}
            if method == "GET" and "/issues?" in url:
                payload = [
                    {
                        "title": emeritus.ISSUE_TITLE,
                        "number": 1,
                        "user": {"login": "bot"},
                    }
                ] if existing_issue else []
            elif method in ("POST", "PATCH") and "/issues" in url:
                followup_captured.update(data)
                followup_captured["method"] = method
                payload = {"html_url": "https://github.com/x/y/issues/1"}
            elif method == "POST" and url.endswith("/pulls"):
                pr_captured.update(data)
                payload = {"html_url": "https://github.com/x/y/pull/1"}
            elif method == "POST" and url.endswith("/merge-upstream"):
                payload = {}
            else:
                raise AssertionError(f"Unexpected request: {method} {url}")
            response.read.return_value = json.dumps(payload).encode("utf-8")
            return response

        def fake_fetch_security_insights(repo):
            return security_tuple

        with mock.patch.object(emeritus, "_get_fork_owner", return_value="bot"), \
             mock.patch.object(emeritus, "_get_default_branch_sha", return_value=("abc", "main")), \
             mock.patch.object(emeritus, "_ensure_fork"), \
             mock.patch.object(emeritus, "_ensure_branch"), \
             mock.patch.object(emeritus, "request_with_retry", side_effect=fake_request), \
             mock.patch.object(emeritus, "_find_membership_document", return_value=readme_tuple), \
             mock.patch.object(emeritus, "_fetch_security_insights", side_effect=fake_fetch_security_insights), \
             mock.patch.object(emeritus, "_update_file", side_effect=fake_update_file), \
             mock.patch("builtins.print"):
            emeritus.create_emeritus_prs(self.REPORT, {}, "2026-01-01")

        return {
            "update_file": update_file_calls,
            "pr_body": pr_captured.get("body"),
            "followup_body": followup_captured.get("body"),
            "followup_method": followup_captured.get("method"),
        }

    def _security_write(self, result):
        """Return the security-insights content the run committed."""
        for path, content, _ in result["update_file"]:
            if path == ".github/security-insights.yml":
                return content
        raise AssertionError("security-insights.yml was not written")

    def test_pr_opens_when_only_security_insights_changes(self):
        """README already lists Alice as Emeritus, but security-insights.yml
        still has her. The script should still open a PR with just the
        security-insights edit — not fall through to a follow-up issue.
        """
        result = self._run_with_mocks(
            readme_tuple=(self.README_ALREADY_EMERITUS, "sha", "README.md"),
            security_tuple=(
                self.SI_V2_WITH_ALICE_AND_BOB, "si-sha", ".github/security-insights.yml",
            ),
        )

        # Exactly one file written: the security-insights edit.
        self.assertEqual(1, len(result["update_file"]))
        path, content, message = result["update_file"][0]
        self.assertEqual(".github/security-insights.yml", path)
        self.assertNotIn("https://github.com/alice", content)
        self.assertIn("security-insights", message)
        # PR body mentions the security-insights update.
        self.assertIn("security-insights.yml", result["pr_body"])

    def test_pr_commits_both_files_when_both_change(self):
        """Both README and security-insights.yml carry Alice — both files
        should be committed on the branch.
        """
        result = self._run_with_mocks(
            readme_tuple=(self.README_WITH_ALICE_ACTIVE, "sha", "README.md"),
            security_tuple=(
                self.SI_V2_WITH_ALICE_AND_BOB, "si-sha", ".github/security-insights.yml",
            ),
        )

        self.assertEqual(2, len(result["update_file"]))
        paths = [path for path, _, _ in result["update_file"]]
        self.assertIn("README.md", paths)
        self.assertIn(".github/security-insights.yml", paths)
        # PR body mentions security-insights as additional context.
        self.assertIn("security-insights.yml", result["pr_body"])

    def test_followup_issue_preserves_existing_path_when_no_files_change(self):
        """Alice is already Emeritus in README and the repo has no
        security-insights file. The script should create a follow-up issue
        and pass no security notes.
        """
        result = self._run_with_mocks(
            readme_tuple=(self.README_ALREADY_EMERITUS, "sha", "README.md"),
            security_tuple=None,
        )

        self.assertEqual([], result["update_file"])
        self.assertIsNone(result["pr_body"])
        self.assertEqual("POST", result["followup_method"])
        self.assertIn("@alice", result["followup_body"])
        self.assertNotIn("security-insights", result["followup_body"])

    def test_pr_body_warns_when_contact_entries_lack_social(self):
        """A file whose contact entries have `name:` but no `social:` URLs
        can't be edited automatically. The PR body should warn the
        maintainer to double-check manually.
        """
        si_without_social = (
            "header:\n"
            "  schema-version: 2.0.0\n"
            "  last-updated: '2026-01-01'\n"
            "project:\n"
            "  administrators:\n"
            "    - name: Alice Example\n"
            "      affiliation: Example Corp\n"
            "      social: https://github.com/alice\n"
            "      primary: true\n"
            "repository:\n"
            "  core-team:\n"
            "    - name: Alice Example\n"
            "      affiliation: Example Corp\n"
        )
        result = self._run_with_mocks(
            readme_tuple=(self.README_WITH_ALICE_ACTIVE, "sha", "README.md"),
            security_tuple=(si_without_social, "si-sha", ".github/security-insights.yml"),
        )

        self.assertIsNotNone(result["pr_body"])
        self.assertIn("without GitHub profile URLs", result["pr_body"])

    def test_pr_and_followup_warn_for_missing_empty_or_non_github_social(self):
        for readme, body_key in (
            (self.README_WITH_ALICE_ACTIVE, "pr_body"),
            (self.README_ALREADY_EMERITUS, "followup_body"),
        ):
            for social_line in (
                "",
                "      social:\n",
                "      social: ''\n",
                "      social: https://www.linkedin.com/in/alice\n",
            ):
                with self.subTest(body_key=body_key, social_line=social_line):
                    doc = (
                        "header:\n"
                        "  schema-version: 2.0.0\n"
                        "repository:\n"
                        "  core-team:\n"
                        "    - name: Alice Example\n"
                        "      primary: true\n"
                        + social_line
                    )
                    result = self._run_with_mocks(
                        (readme, "sha", "README.md"),
                        (doc, "si-sha", ".github/security-insights.yml"),
                    )

                    self.assertIn("[!WARNING]", result[body_key])
                    self.assertIn("without GitHub profile URLs", result[body_key])

    def test_github_profiles_do_not_trigger_manual_check(self):
        for social in (
            "https://github.com/bob",
            '"HTTPS://GitHub.com/Bob/" # profile',
            "'https://github.com/bob'",
        ):
            with self.subTest(social=social):
                doc = (
                    "header:\n"
                    "  schema-version: 2.0.0\n"
                    "repository:\n"
                    "  core-team:\n"
                    "    - name: Bob Example\n"
                    "      primary: true\n"
                    f"      social: {social}\n"
                )
                result = self._run_with_mocks(
                    (self.README_ALREADY_EMERITUS, "sha", "README.md"),
                    (doc, "si-sha", ".github/security-insights.yml"),
                )

                self.assertNotIn("[!WARNING]", result["followup_body"])

    def test_pr_body_warns_when_the_primary_contact_is_removed(self):
        """Alice carries `primary: true`, so removing her leaves the list
        with no first point of contact. Nothing here can pick the
        replacement, so the PR body has to ask a maintainer for one.
        """
        result = self._run_with_mocks(
            readme_tuple=(self.README_WITH_ALICE_ACTIVE, "sha", "README.md"),
            security_tuple=(
                self.SI_V2_WITH_ALICE_AND_BOB, "si-sha", ".github/security-insights.yml",
            ),
        )

        self.assertNotIn("primary: true", self._security_write(result))
        self.assertIn("no longer marks a primary contact", result["pr_body"])

    def test_pr_body_stays_quiet_when_a_primary_contact_remains(self):
        """Bob holds the designation here, so Alice's removal leaves
        nothing for a maintainer to set.
        """
        doc = self.SI_V2_WITH_ALICE_AND_BOB.replace(
            "social: https://github.com/alice\n      primary: true",
            "social: https://github.com/alice\n      primary: false",
        ).replace(
            "social: https://github.com/bob\n      primary: false",
            "social: https://github.com/bob\n      primary: true",
        )
        result = self._run_with_mocks(
            readme_tuple=(self.README_WITH_ALICE_ACTIVE, "sha", "README.md"),
            security_tuple=(doc, "si-sha", ".github/security-insights.yml"),
        )

        self.assertIn("primary: true", self._security_write(result))
        self.assertNotIn("primary contact", result["pr_body"])

    def test_pr_separates_security_update_note_and_unresolved_warning(self):
        doc = self.SI_V2_WITH_ALICE_AND_BOB + (
            "repository:\n"
            "  core-team:\n"
            "    - name: Alice Example\n"
            "      social: https://github.com/alice\n"
            "      primary: true\n"
        )
        result = self._run_with_mocks(
            (self.README_ALREADY_EMERITUS, "sha", "README.md"),
            (doc, "si-sha", ".github/security-insights.yml"),
        )

        self.assertIn(
            "above member(s).\n\n> [!WARNING]", result["pr_body"]
        )
        self.assertIn("still references @alice", result["pr_body"])
        self.assertIsNone(result["followup_body"])

    def test_followup_create_and_update_preserve_both_security_warnings(self):
        doc = (
            "header:\n"
            "  schema-version: 2.0.0\n"
            "project:\n"
            "  administrators:\n"
            "    - name: Alice Example\n"
            "      social: https://github.com/alice\n"
            "      primary: true\n"
            "repository:\n"
            "  core-team:\n"
            "    - name: Alice Example\n"
            "      affiliation: Example Corp\n"
        )
        for existing_issue in (False, True):
            with self.subTest(existing_issue=existing_issue):
                result = self._run_with_mocks(
                    (self.README_ALREADY_EMERITUS, "sha", "README.md"),
                    (doc, "si-sha", ".github/security-insights.yml"),
                    existing_issue=existing_issue,
                )

                self.assertEqual([], result["update_file"])
                self.assertIsNone(result["pr_body"])
                self.assertEqual(
                    "PATCH" if existing_issue else "POST", result["followup_method"]
                )
                self.assertIn("still references @alice", result["followup_body"])
                self.assertIn(
                    "update the file manually.\n\n> [!WARNING]",
                    result["followup_body"],
                )
                self.assertIn("without GitHub profile URLs", result["followup_body"])


if __name__ == "__main__":
    unittest.main()
