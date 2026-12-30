"""베타 업데이트 목록의 이전 버전 유지와 재게시 검증."""
import json
from pathlib import Path
import unittest
from unittest.mock import patch
from xml.etree import ElementTree as ET

from desktop_release import KEY, complete_draft, download, feed


class DesktopReleaseTests(unittest.TestCase):
    def test_patch_keeps_previous_release(self):
        first = feed(None, "0.1.0", "first", 1, "a")
        patch = feed(first, "0.1.1", "second", 2, "b")
        items = ET.fromstring(patch).findall("channel/item")
        self.assertEqual([i.findtext(KEY + "version") for i in items], ["0.1.1", "0.1.0"])
        self.assertEqual(items[0].find("enclosure").get(KEY + "edSignature"), "b")

    def test_delayed_release_cannot_prepend_an_older_update(self):
        first = feed(None, "0.1.9", "first", 1, "a")
        current = feed(first, "0.1.10", "current", 2, "b")
        with self.assertRaisesRegex(ValueError, "Newer desktop"):
            feed(current, "0.1.8", "late", 3, "c")

    def test_retry_does_not_replace_assets(self):
        first = feed(None, "0.1.0", "first", 1, "a")
        self.assertIsNone(feed(first, "0.1.0", "first", 1, "a"))
        with self.assertRaises(ValueError):
            feed(first, "0.1.0", "first", 1, "b")

    def test_resume_draft_uploads_only_missing_asset(self):
        archive = Path(__file__)
        dmg = Path("missing.dmg")
        with patch("desktop_release.gh") as gh, patch("subprocess.check_output", return_value=archive.read_bytes()):
            complete_draft("desktop-v0.1.0", (archive, dmg), [{"name": archive.name}])
            self.assertEqual([call.args[1] for call in gh.call_args_list], ["upload", "edit"])
            self.assertIn(dmg.name, gh.call_args_list[0].args)
        with patch("desktop_release.gh") as gh, patch("subprocess.check_output", return_value=b"changed"):
            with self.assertRaises(ValueError):
                complete_draft("desktop-v0.1.0", (archive, dmg), [{"name": archive.name}])
            gh.assert_not_called()


class CoreBuildTests(unittest.TestCase):
    def test_invalid_request_stops_before_lookup(self):
        with patch("desktop_release.gh") as gh:
            for run_id, version in [("42?", "0.1.3"), ("0", "0.1.3"), ("42", "0.01.3")]:
                with self.assertRaises(ValueError):
                    download(run_id, version, "desktop")
            gh.assert_not_called()

    def test_download_requires_exact_successful_build_while_core_waits(self):
        sha = "a" * 40
        run = dict(path=".github/workflows/desktop-release.yml", event="workflow_run",
                   head_branch="main", head_repository={"id": 1253185495}, status="in_progress")
        build = dict(name=f"Build desktop 0.1.3 {sha}", status="completed", conclusion="success")
        for source, changes in [(sha, {}), ("b" * 40, {}), (sha, dict(conclusion="failure")),
                                (sha, dict(status="in_progress")), (sha, dict(name="other"))]:
            replies = [json.dumps(run), source, json.dumps({"jobs": [{**build, **changes}]}), ""]
            with self.subTest(source=source, changes=changes), patch("desktop_release.gh", side_effect=replies) as gh:
                if source == sha and not changes:
                    download("42", "0.1.3", "desktop")
                    self.assertEqual(gh.call_args.args[:3], ("run", "download", "42"))
                else:
                    with self.assertRaises(ValueError):
                        download("42", "0.1.3", "desktop")
                    self.assertEqual(gh.call_count, 3)
