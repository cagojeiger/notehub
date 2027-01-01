# NoteHub

노트와 문서를 한곳에서 정리하고 편집하고 검색하는 워크스페이스입니다.

[![macOS 데스크톱 베타 버전](https://raw.githubusercontent.com/cagojeiger/notehub/desktop-updates/desktop.svg)](https://github.com/cagojeiger/notehub/blob/desktop-updates/downloads.md)
[![서버 최신 정식 버전](https://raw.githubusercontent.com/cagojeiger/notehub/desktop-updates/server.svg)](https://github.com/cagojeiger/notehub/releases/latest)

**[Mac용 NoteHub 다운로드](https://github.com/cagojeiger/notehub/blob/desktop-updates/downloads.md)** · [웹에서 열기](https://note.project-jelly.io/) · [모든 릴리스](https://github.com/cagojeiger/notehub/releases)

Mac 앱은 Apple Silicon과 macOS 13 이상에서 사용할 수 있는 베타입니다. 앱을 실행하면 터미널에서 `notehub auth login`, `notehub me`를 사용할 수 있습니다. CLI는 앱과 로그인 및 업데이트를 공유합니다.

## 문서와 도구

- [마크다운 작성 가이드](docs/guides/document-authoring.md)
- [서버 릴리스 노트](https://github.com/cagojeiger/notehub/releases/latest)

## 서비스

- [Renderer](services/renderer/)는 D2 소스를 HTTP로 받아 SVG로 변환합니다. 서비스 버전은 각 디렉터리의 `VERSION` 파일에서 관리합니다.
