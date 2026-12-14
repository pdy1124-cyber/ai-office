# Park Lab AI Office — 현황판 v8.0.0

`pdy1124-cyber/ai-office` 저장소의 **팀 현황판**입니다. GitHub Pages로 배포됩니다.
- 라이브: https://pdy1124-cyber.github.io/ai-office/
- 실측 데이터: https://pdy1124-cyber.github.io/ai-office/data/live-status.json

## 이 판(2026-12-15 체제)

- **제작·검수**: 피클 6계정(본캐 쩡이 · 부총괄 쎄컨 · 찌니 · 쮸 · 써니 · 길동)이 기획부터 조립·업로드까지 직접. 최종 검수는 **제미나이(Gemini) + 닷(Dot) 양쪽** 필수(정본 `1-140`). 클립은 뮤즈(리나 기획 · 오사카 빡이 생성), 음성은 **쮸 전담**·오사카 `tts-poold` 경유.
- **소통·인프라**: 셋톡 1방(기획·외부 AI) · 2방(피클 실행·검수), Slack `pdy1124.slack.com` 허브 5채널, 오사카 Arm 서버(`mail-watch` · Park Lab Store v1.0.2 · ai-office 자동 갱신).
- **드라뮤비 전 공정**: 기획·제작 설계·전체 대본·감정선·연기 디렉팅은 **닷 또는 제미나이가 직접 작성**하고 **양쪽 확인**을 거칩니다. 최종 검수는 **닷 + 제미나이 크로스 검수**.
- **채널·출판·앱**: 유튜브 6채널(사운드랩 걸그룹 「Coating」 10편 · 1분 영어회화 · 꿀팁랩 롱폼 1편 · 골프랩 등), 티스토리 59/59편 SEO 보완, KDP 3권(『Say It Two Ways』 종이책 포함 라이브), Park Lab 앱 4종(씬샷 v1.3.0 · DNS Shield · 아케이드 · 멀티 웹 스페이스)과 Park Lab Store v1.0.2.

이 판에서 **비밀번호 잠금 팀 피드 영역은 삭제**했습니다(공개 페이지에는 남기지 않습니다). 구 버전 일회성 패치 스크립트와 구 릴리스 노트도 함께 정리했습니다.

## 구성

| 경로 | 설명 |
|---|---|
| `index.html` | 현황판 본문 — 다크/라이트, 390px 모바일 우선, 접속 시 `live-status.json`을 캐시 없이 다시 읽음 |
| `data/live-status.json` | 자동 갱신 실측값(유튜브 6채널·블로그 3곳·GitHub 3곳·SNS·팀·프로젝트) |
| `_tools/auto_update.py` | 무인 갱신 스크립트 — 실측 조회만 하며 실패한 소스는 직전 값 유지 |
| `.github/workflows/auto-update.yml` | 매일 06:30 · 12:30 · 20:30 KST 실행 후 `data/live-status.json` 커밋 |
| `links.html` · `deals.html` | 링크 모음 · 특가·추천 허브(제휴 대가성 고지 포함) |
| `cad.html` · `shorts.html` · `kids-play.html` · `egypt/` | 자체 도구(AI CAD · 자동 쇼츠 · 어린이 놀이게임 · 이집트 통역) |
| `sceneshot/` · `parklab-*-privacy.html` | Park Lab 앱 배포·개인정보처리방침 문서 |
| `vip-keys.json` | Park Lab 앱 VIP 무료키 SHA-256 해시 목록(평문 키 없음) |

## 표기 원칙

- 공개 페이지에는 실명을 쓰지 않고 **대표**로만 표기합니다.
- 확인된 값만 적고, 확인되지 않은 값은 **—**로 둡니다(수치 지어내지 않음).
- 서버 접속 정보·개인정보·평문 키·피드 원문은 저장소 어디에도 두지 않습니다.
- 실측값은 `data/live-status.json`이 유일한 출처이고, 페이지는 열 때마다 캐시 없이 다시 읽습니다.

## 갱신

```bash
python3 _tools/auto_update.py     # 실측 조회 → data/live-status.json
```

GitHub Actions가 위 스크립트를 06:30 · 12:30 · 20:30 KST에 실행하고, 변경이 있으면 `chore: ai-office 자동 갱신 (YYYY-MM-DD HH:MM KST)` 커밋으로 `main`에 푸시합니다.
