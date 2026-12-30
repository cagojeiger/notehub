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
