"""macOS CLI 교차 빌드의 러너와 버전 선택을 확인한다."""
from pathlib import Path
import unittest


class ReleaseCliTests(unittest.TestCase):
    def test_macos_builds_use_intel_and_versioned_source_toolchain(self):
        workflow = (Path(__file__).parents[1] / "workflows/release.yml").read_text()
        cli = workflow.split("\n  cli:\n", 1)[1].split("\n  publish-image:", 1)[0]
        for arch in ("x86_64", "aarch64"):
            self.assertIn(f"- target: {arch}-apple-darwin\n            runner: macos-15-intel", cli)
        install, build = cli.split('run: rustup target add "$TARGET"', 1)
        self.assertIn("working-directory: source", install.rsplit("- name:", 1)[1])
        build = build.split("- name: Build NoteHub CLI", 1)[1].split("- name:", 1)[0]
        self.assertIn("working-directory: source", build)
        self.assertIn("VERSION: ${{ needs.version.outputs.version }}", build)
        self.assertIn('-p "notehub-cli@$VERSION" --target "$TARGET"', build)
