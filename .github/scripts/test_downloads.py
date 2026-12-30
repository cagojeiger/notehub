from pathlib import Path
import unittest
from downloads import render


class DownloadTests(unittest.TestCase):
    def setUp(self):
        self.server = dict(tag_name="v0.4.49", draft=False, prerelease=False,
                           assets=[dict(name="notehub-cli-installer.sh", state="uploaded", size=10)])
        self.app = dict(tag_name="desktop-v0.1.10", draft=False, prerelease=True,
                        assets=[dict(name="NoteHub-0.1.10." + ext, state="uploaded", size=10)
                                for ext in ("dmg", "zip")])

    def generate(self):
        feed = """<rss xmlns:s="http://www.andymatuschak.org/xml-namespaces/sparkle"><channel>
        <item><s:version>0.1.9</s:version></item><item><s:version>0.1.10</s:version></item>
        </channel></rss>"""
        return render(feed, {"latest": self.server, "tags/desktop-v0.1.10": self.app}.__getitem__)

    def test_independent_versions(self):
        first = self.generate()
        self.assertIn("0.1.10", first["desktop.svg"])
        self.assertIn("/download/desktop-v0.1.10/NoteHub-0.1.10.dmg", first["downloads.md"])
        self.server["tag_name"] = "v0.4.50"
        second = self.generate()
        self.assertEqual(first["desktop.svg"], second["desktop.svg"])
        self.assertIn("0.4.50", second["server.svg"])
        self.assertIn("/tag/v0.4.50", second["downloads.md"])

    def test_partial_release(self):
        for asset in self.app["assets"] + self.server["assets"]:
            with self.subTest(asset=asset["name"]):
                asset["size"] = 0
                with self.assertRaises(ValueError):
                    self.generate()
                asset["size"] = 10

    def test_unpublished_release(self):
        for release in (self.server, self.app):
            release["draft"] = True
            with self.assertRaises(ValueError):
                self.generate()
            release["draft"] = False

    def test_both_release_workflows_trigger_refresh(self):
        workflows = Path(__file__).resolve().parents[1] / "workflows"
        trigger = (workflows / "downloads.yml").read_text()
        for file in ("release.yml", "desktop-release.yml"):
            name = (workflows / file).read_text().splitlines()[0].removeprefix("name: ").strip('"')
            pattern = name.replace("[", r"\[").replace("]", r"\]")
            self.assertIn(f"- '{pattern}'", trigger)
