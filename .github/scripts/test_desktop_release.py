"""베타 업데이트 목록의 이전 버전 유지와 재게시 검증."""
import unittest
from xml.etree import ElementTree as ET
from desktop_release import feed, KEY


class DesktopReleaseTests(unittest.TestCase):
    def test_patch_keeps_previous_release(self):
        first = feed(None, "0.1.0", "first", 1, "a")
        patch = feed(first, "0.1.1", "second", 2, "b")
        items = ET.fromstring(patch).findall("channel/item")
        self.assertEqual([i.findtext(KEY + "version") for i in items], ["0.1.1", "0.1.0"])
        self.assertEqual(items[0].find("enclosure").get(KEY + "edSignature"), "b")

    def test_retry_does_not_replace_assets(self):
        first = feed(None, "0.1.0", "first", 1, "a")
        self.assertIsNone(feed(first, "0.1.0", "first", 1, "a"))
        with self.assertRaises(ValueError):
            feed(first, "0.1.0", "first", 1, "b")

    def test_resume_draft_uploads_only_missing_asset(self):
        from unittest.mock import patch
        from pathlib import Path
        from desktop_release import complete_draft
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
