"""공개 릴리스와 Sparkle 피드에서 README 버전 표시와 다운로드 안내를 생성한다."""
import json
from pathlib import Path
import re
import subprocess
import sys
import xml.etree.ElementTree as ET

REPO = "cagojeiger/notehub"
RELEASES = f"https://github.com/{REPO}/releases"
VERSION = r"(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}"


def release(tag):
    return json.loads(subprocess.check_output(["gh", "api", f"repos/{REPO}/releases/{tag}"]))


def badge(label, version, color):
    width = 12 + 8 * len(version)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{110+width}" height="24" role="img" aria-label="{label} {version}">
  <title>{label} {version}</title>
  <rect width="100%" height="24" rx="5" fill="{color}"/>
  <path d="M5 0H110V24H5Q0 24 0 19V5Q0 0 5 0" fill="#31313b"/>
  <g fill="white" text-anchor="middle" font-family="Verdana,sans-serif" font-size="12">
    <text x="55" y="16">{label}</text>
    <text x="{110+width//2}" y="16">{version}</text>
  </g>
</svg>
'''


def uploaded(release):
    return {a["name"] for a in release["assets"] if a["state"] == "uploaded" and a["size"] > 0}


def render(feed, lookup=release):
    server = lookup("latest")
    tag = server["tag_name"]
    if server["draft"] or server["prerelease"] or not re.fullmatch("v" + VERSION, tag):
        raise ValueError("서버 정식 릴리스를 확인할 수 없습니다.")

    if "notehub-cli-installer.sh" not in uploaded(server):
        raise ValueError("독립 CLI 설치 파일을 확인할 수 없습니다.")

    versions = ET.fromstring(feed).findall("channel/item/{http://www.andymatuschak.org/xml-namespaces/sparkle}version")
    numbers = [v.text for v in versions if re.fullmatch(VERSION, v.text or "")]
    version = max(numbers, key=lambda v: tuple(map(int, v.split("."))))
    desktop = f"desktop-v{version}"
    app = lookup(f"tags/{desktop}")
    dmg = f"NoteHub-{version}.dmg"
    if (app["draft"] or not app["prerelease"] or app["tag_name"] != desktop
            or not {dmg, f"NoteHub-{version}.zip"} <= uploaded(app)):
        raise ValueError("데스크톱 베타의 공개 설치 파일을 확인할 수 없습니다.")

    guide = f"""# Mac용 NoteHub

**[NoteHub {version} 베타 다운로드 (.dmg)]({RELEASES}/download/{desktop}/{dmg})** · [릴리스 노트]({RELEASES}/tag/{desktop})

Apple Silicon · macOS 13 이상

1. DMG를 열고 **NoteHub**를 응용 프로그램 폴더로 드래그합니다.
2. 응용 프로그램에서 **NoteHub**를 실행합니다. 화면 상단 메뉴 막대에 앱이 나타납니다.
3. 이후에는 앱이 업데이트를 자동으로 확인합니다. 다운로드한 업데이트는 앱을 종료할 때 적용될 수 있습니다.

이 베타는 Apple Developer ID 서명과 공증을 받지 않아 처음 실행할 때 macOS 경고가 표시될 수 있습니다. [Apple의 앱 열기 안내](https://support.apple.com/ko-kr/102445)를 확인하세요. ZIP 파일은 Sparkle 자동 업데이트용입니다.

## 서버와 독립 CLI

[서버 {tag} 릴리스 노트 및 독립 CLI 다운로드]({RELEASES}/tag/{tag})

Mac 앱에는 전용 CLI가 포함되어 있어 독립 CLI를 따로 설치할 필요가 없습니다.
"""
    return {"desktop.svg": badge("Desktop beta", version, "#6441bd"),
            "server.svg": badge("Server", tag[1:], "#14634e"), "downloads.md": guide}


if __name__ == "__main__":
    root = Path(sys.argv[1])
    for name, content in render((root / "appcast.xml").read_bytes()).items():
        (root / name).write_text(content, encoding="utf-8")
