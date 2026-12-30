"""Core에서 서명한 데스크톱 베타를 게시하고 기존 피드에 추가한다."""
import base64
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

REPO = "cagojeiger/notehub"
BRANCH = "desktop-updates"
VERSION = re.compile(r"(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}")
PUBLIC_KEY = "nVJhy88CTgGqtXwwaFOs+RoSHCLOMl4ac8VQwN/jnI0="
NS = "http://www.andymatuschak.org/xml-namespaces/sparkle"
KEY = "{" + NS + "}"
ET.register_namespace("sparkle", NS)


def gh(*args, data=None):
    return subprocess.check_output(["gh", *args], input=data, text=True).strip()


def download(run_id, version, folder):
    if not re.fullmatch(r"[1-9][0-9]*", run_id) or not VERSION.fullmatch(version):
        raise ValueError("Invalid run ID or version")
    core = "cagojeiger/notehub-core"
    path = f"repos/{core}/actions/runs/{run_id}"
    run = json.loads(gh("api", path))
    if (run["path"] != ".github/workflows/desktop-release.yml" or run["head_branch"] != "main"
            or run["head_repository"]["id"] != 1253185495
            or run["event"] not in ("workflow_dispatch", "workflow_run")
            or run["status"] != "in_progress"):
        raise ValueError("Unexpected Core release run")
    source = gh("api", f"repos/{core}/git/ref/tags/desktop-v{version}", "--jq", ".object.sha")
    # Core는 게시 결과를 기다린다. 서명과 업로드까지 끝난 빌드 작업만 확인한다.
    jobs = json.loads(gh("api", f"{path}/jobs?filter=latest"))["jobs"]
    builds = [job for job in jobs if job["name"] == f"Build desktop {version} {source}"]
    if len(builds) != 1 or builds[0]["status"] != "completed" or builds[0]["conclusion"] != "success":
        raise ValueError("Missing successful tagged Core build")
    gh("run", "download", run_id, "-R", core, "-n", f"desktop-beta-{version}", "-D", str(folder))


def verify(path, pub=PUBLIC_KEY):
    signature = path.with_suffix(path.suffix + ".sig").read_text().strip()
    with tempfile.TemporaryDirectory() as directory:
        key, sig = Path(directory, "public.der"), Path(directory, "signature")
        # Ed25519 SubjectPublicKeyInfo
        key.write_bytes(bytes.fromhex("302a300506032b6570032100") + base64.b64decode(pub, validate=True))
        sig.write_bytes(base64.b64decode(signature, validate=True))
        subprocess.run(["openssl", "pkeyutl", "-verify", "-pubin", "-keyform", "DER",
                        "-inkey", key, "-rawin", "-in", path, "-sigfile", sig], check=True)
    return signature


def feed(previous, version, url, length, signature):
    rss = ET.fromstring(previous or '<rss version="2.0"><channel><title>NoteHub Desktop Beta</title></channel></rss>')
    channel = rss.find("channel")
    for item in channel.findall("item"):
        existing = item.findtext(KEY + "version")
        if tuple(map(int, existing.split("."))) > tuple(map(int, version.split("."))):
            raise ValueError("Newer desktop version already published")
        if existing == version:
            enclosure = item.find("enclosure")
            if enclosure.get(KEY + "edSignature") == signature and enclosure.get("url") == url:
                return None
            raise ValueError("Version already published with different content")
    item = ET.Element("item")
    channel.insert(1, item)
    ET.SubElement(item, "title").text = version
    for name, value in [("version", version), ("shortVersionString", version),
                        ("minimumSystemVersion", "13.0"), ("hardwareRequirements", "arm64")]:
        ET.SubElement(item, KEY + name).text = value
    ET.SubElement(item, "enclosure", {"url": url, "length": str(length),
                  "type": "application/octet-stream", KEY + "edSignature": signature})
    ET.indent(rss)
    return ET.tostring(rss, encoding="utf-8", xml_declaration=True)


def complete_draft(tag, files, assets):
    existing = {a["name"] for a in assets}
    if existing - {path.name for path in files}:
        raise ValueError("Unexpected draft assets")
    for path in files:
        if path.name not in existing:
            gh("release", "upload", tag, str(path), "-R", REPO)
        else:
            data = subprocess.check_output(["gh", "release", "download", tag, "-R", REPO,
                                            "--pattern", path.name, "--output", "-"])
            if data != path.read_bytes():
                raise ValueError("Draft artifact mismatch")
    gh("release", "edit", tag, "-R", REPO, "--draft=false", "--prerelease", "--latest=false")


def publish(version, folder):
    if not VERSION.fullmatch(version):
        raise ValueError("Invalid version")
    tag = "desktop-v" + version
    archive, dmg = (folder / f"NoteHub-{version}.{suffix}" for suffix in ("zip", "dmg"))
    signature = verify(archive)
    verify(dmg)
    api = f"repos/{REPO}"
    base = gh("api", f"{api}/commits/{BRANCH}", "--jq", ".sha")
    old = gh("api", f"{api}/git/trees/{base}", "--jq", '.tree[] | select(.path=="appcast.xml") | .sha')
    previous = base64.b64decode(gh("api", f"{api}/git/blobs/{old}", "--jq", ".content")) if old else None
    url = f"https://github.com/{REPO}/releases/download/{tag}/{archive.name}"
    xml = feed(previous, version, url, archive.stat().st_size, signature)
    try:
        release = json.loads(gh("release", "view", tag, "-R", REPO, "--json", "isDraft,isPrerelease,assets"))
    except subprocess.CalledProcessError:
        gh("release", "create", tag, "-R", REPO, "--draft", "--prerelease", "--latest=false",
           "--title", f"NoteHub Desktop {version} (macOS arm64 beta)",
           "--notes", "Apple Silicon, macOS 13 이상. Sparkle 서명 사용. Apple Developer ID 서명과 공증이 없는 베타입니다.")
        release = {"isDraft": True, "isPrerelease": True, "assets": []}
    if not release["isPrerelease"]:
        raise ValueError("Expected a pre-release")
    if release["isDraft"]:
        complete_draft(tag, (archive, dmg), release["assets"])
    for asset in (archive, dmg):
        downloaded = subprocess.check_output(["curl", "--retry", "4", "--retry-all-errors", "-fsSL",
                                              f"https://github.com/{REPO}/releases/download/{tag}/{asset.name}"])
        if downloaded != asset.read_bytes():
            raise ValueError("Published artifact mismatch")
    if xml is not None:
        body = dict(branch=BRANCH, message=f"chore(desktop): {version} 업데이트 게시",
                    content=base64.b64encode(xml).decode())
        if old:
            body["sha"] = old
        gh("api", "-X", "PUT", f"{api}/contents/appcast.xml", "--input", "-", data=json.dumps(body))


if __name__ == "__main__":
    folder = Path(os.environ["RUNNER_TEMP"], "desktop")
    if sys.argv[1:] == ["download"]:
        download(os.environ["RUN_ID"], os.environ["VERSION"], folder)
    elif sys.argv[1:] == ["publish"]:
        publish(os.environ["VERSION"], folder)
    else:
        sys.exit("Expected download or publish")
