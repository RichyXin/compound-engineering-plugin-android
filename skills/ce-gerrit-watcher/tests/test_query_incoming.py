import importlib.util
import sys
import unittest
from datetime import datetime
from pathlib import Path


SCRIPTS = Path(__file__).parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
SPEC = importlib.util.spec_from_file_location("query_incoming", SCRIPTS / "query-incoming.py")
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class QueryIncomingTest(unittest.TestCase):
    def test_current_patch_set_comment_suppresses_candidate(self):
        row = {
            "number": 123,
            "currentPatchSet": {"number": 4, "revision": "abcdef123", "approvals": []},
            "comments": [
                {"patchSet": 3, "reviewer": {"username": "reviewer"}},
                {"patchSet": 4, "reviewer": {"username": "reviewer"}},
            ],
        }
        result = MODULE.enrich(row, "reviewer")
        self.assertTrue(result["my_review"]["commented"])
        self.assertFalse(result["needs_review"])

    def test_new_patch_set_is_not_suppressed_by_old_comment(self):
        row = {
            "number": 123,
            "currentPatchSet": {"number": 5, "revision": "abcdef124", "approvals": []},
            "comments": [{"patchSet": 4, "reviewer": {"username": "reviewer"}}],
        }
        result = MODULE.enrich(row, "reviewer")
        self.assertFalse(result["my_review"]["reviewed"])
        self.assertTrue(result["needs_review"])

    def test_default_cache_directory_uses_user_cache(self):
        cache_dir = MODULE.private_cache_dir()
        self.assertEqual(Path.home() / ".cache" / "compound-engineering" / "ce-gerrit-watcher", cache_dir)

    def test_branch_exclusions_are_exact_and_trimmed(self):
        excluded = MODULE.normalized_branch_exclusions([
            " release/vehicle_hqx.4.5.6_20260511 ",
            "",
            "release/vehicle_hqx.4.5.6_20260511",
        ])

        self.assertTrue(MODULE.is_excluded_branch(
            {"branch": "release/vehicle_hqx.4.5.6_20260511"},
            excluded,
        ))
        self.assertFalse(MODULE.is_excluded_branch(
            {"branch": "release/vehicle_hqx.4.5.6_20260511_hotfix"},
            excluded,
        ))

    def test_since_query_converts_beijing_watermark_to_gerrit_utc(self):
        from zoneinfo import ZoneInfo

        watermark = datetime(2026, 8, 14, 16, 0, tzinfo=ZoneInfo("Asia/Shanghai"))
        query = MODULE.since_query(
            {"query_templates": {"incoming_reviews_since": "gerrit query after:<since>"}},
            watermark,
        )

        self.assertIn('after:"2026-08-14 08:00:00"', query)

    def test_fetch_incoming_summaries_uses_full_list_query(self):
        calls = []
        original = MODULE.ssh_query

        def fake_ssh_query(config, query, reporter=None):
            calls.append(query)
            return [{"number": 1133468}, {"type": "stats", "rowCount": 1}]

        MODULE.ssh_query = fake_ssh_query
        try:
            summaries, query = MODULE.fetch_incoming_summaries({
                "query_templates": {
                    "incoming_reviews": "gerrit query status:open reviewer:self --current-patch-set --format JSON",
                    "incoming_reviews_since": "gerrit query status:open reviewer:self after:<since> --format JSON",
                }
            })
        finally:
            MODULE.ssh_query = original

        self.assertEqual([{"number": 1133468}], summaries)
        self.assertEqual(calls, [query])
        self.assertNotIn("after:", query)

    def test_unchanged_summary_reuses_cached_detail(self):
        cached = {
            "number": 1133468,
            "comments": [{"patchSet": 1, "reviewer": {"username": "reviewer"}}],
            "currentPatchSet": {"number": 1, "approvals": []},
        }
        summary = {"number": 1133468, "currentPatchSet": {"number": 1, "approvals": []}}

        self.assertIs(cached, MODULE.reuse_cached_row(summary, {"1133468": cached}, "reviewer"))


if __name__ == "__main__":
    unittest.main()
