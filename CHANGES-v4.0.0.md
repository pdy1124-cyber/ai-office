# ai-office v4.0.0 — 첫 화면 풀스크린 골프장 개편 (2026-12-04)

찌니(@ppdy1124) 측(시영 님 지시) 위임 작업. `index.html` 첫 화면만 풀스크린 야외 골프장 무대로 교체했고,
`data/*.json` 무인 자동 갱신 로더 · 승인/미리보기 모달 · 기존 링크 로직은 그대로 두었습니다.

## 1. 첫 화면 (index.html)

- **무대**: 100svh 풀스크린 필드. `assets/golf_bg_v36.webp` 위에 골든아워 그레이드·비네트.
- **좌상단**: `AI OFFICE · 12-04` (날짜 동적: `#heroDate`, 현지 시간 기준) + 부제
  `필드 위 캐릭터·부스를 누르면 상세가 열립니다 · 보고가 없으면 스윙 연습 중`
  + 도구 링크 `cad.html` · `shorts.html` · `kids-play.html` (기존 경로 그대로) + `✅ 승인 대기 N` 버튼.
- **우상단 다크 글래스 부스 4**: 주식 트래커 · 골프카트 · 내보험사용법 · 인스타그램.
  누르면 기존 상세 패널(`#panel`, 이제 우측 드로어)이 열리고, 각 부스에 연결 링크가 있습니다.
- **중앙 필드 캐릭터**: 쩡이·쎄컨·인스팅트·뮤즈 4인 + 대표(최종 승인자, 우측).
  머리 위 상태 칩(대기/오더 접수/제작 착수/승인 대기…)과 발밑 명패, 기존 결재라인 시뮬레이터 이동·말풍선 그대로.
  클릭 → 기존 상세 드로어, 대표 클릭 → 승인 대기 안건.
- **필드 라이브 캠**: 실사 여성 골퍼 4종을 필드 위 라이브 창으로 재생·자동 전환(9초) + 직접 전환 탭.
- **하단**: `데이터 기준 2026-12-04 10:40 KST · 12월 4일 (금)`(=`data/` 기준 시각, #stamp),
  결재 HUD, `자동 갱신 12-04 12:34 KST`(`data/live-status.json`의 generatedAtKst), 실시간 시계.
- **존 칩 줄**: 기존 7개 존(회의실·라운지·꿀팁랩·회화·사운드랩·싸다싸·골프랩)을 하단 칩으로 정리.
- **상세 드로어**: 기존 `#panel`을 우측 슬라이드 드로어로. ESC/배경/✕로 닫힘.
- **반응형**: 1440×900 데스크톱 / 390×844 모바일 / 768 / 1920 검증. 가로 스크롤 0, 글자 겹침 없음.

## 2. 실사 여성 골퍼 영상 4종 (`assets/videos/`)

| 파일 | 장면 | 출처(Pexels) | 원본 | 적용본 |
|---|---|---|---|---|
| `cart.mp4` | ① 골프카트 타기·이동 | https://www.pexels.com/video/9362360/ | 4K | 960×540 · 7.5s · 562KB |
| `driver.mp4` | ② 드라이버 스윙 | https://www.pexels.com/video/37995800/ | 4K | 960×540 · 7.5s · 315KB |
| `iron.mp4` | ③ 아이언 스윙 | https://www.pexels.com/video/37995807/ | 4K | 960×540 · 8.0s · 339KB |
| `putt.mp4` | ④ 퍼팅 | https://www.pexels.com/video/9362383/ | 4K | 960×540 · 7.5s · 575KB |

- Pexels 라이선스(무료·상업적 이용 가능·출처 표기 불요). H.264 baseline/high · yuv420p · 무음 · `+faststart`, `muted playsinline loop autoplay`.
- 프레임을 직접 추출해 육안 확인했습니다. **노란 팬츠/부자연스러운 모델(6541858·6541669·6533024 계열)은 제외**.
- 같은 계열 촬영(빨간 폴로+버킷햇, 9362360·9362383)을 카트·퍼팅에 써서 톤을 맞췄습니다.
- `*.jpg`는 포스터(자동재생 차단·네트워크 실패 시 폴백 프레임).

## 3. 유지한 것 (호환성)

- `data/live-status.json` fetch·렌더(`renderLive`)·`#liveStamp`·실패 시 내장 스냅샷 폴백 그대로.
- 승인 모달(`#apprModal`)·미리보기 모달(`#pvModal`)·결재라인 시뮬레이터(SEQ/TLINE)·KPI·스택·보드 섹션 그대로.
- `PEOPLE`/`ZONES` 데이터, `select()` 상세 로직, `cad.html`·`shorts.html`·`kids-play.html`·`links.html` 링크 그대로.
- 바뀐 것: 상단 헤더/장면(`.stage-wrap`, `.topbar`) → `.hero`; `.chips`는 숨김(존 칩 줄로 대체);
  `select(id, open)`에 드로어 오픈 인자 추가(초기 호출은 닫힌 상태).

## 4. 검증

- 로컬 HTTP 서버 + Playwright(Chromium) 실측.
- 1440×900 / 390×844 / 768×1024 / 1920×1080 — 가로 오버플로 0, 콘솔 오류 0, 404 0.
- `data/live-status.json` 로드 확인(`자동 갱신 12-04 12:34 KST`), 승인 모달 5건, 부스 4 → 드로어, 영상 4종 `currentTime` 진행 확인.
- 스크린샷: `preview_desktop.png`(1440×900) · `preview_mobile.png`(390×844) · `preview_panel.png` · `preview_approval.png` · `preview_mobile_panel.png`.
