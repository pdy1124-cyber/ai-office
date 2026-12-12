# ai-office v7.2.3 — 정본 오기 · 예고편 링크 · SNS 연동 · 실측표 동적 전환 (2026-12-13)

12-13 00:05 전체 점검(`work/full_audit_20261213.md`)과 써니(@pppppdy1124) 현황판 실측 처방을 함께 반영한 판입니다.

## 1. 정본 버전 오기 — `v1.6.75` → `v1.6.74`

- `_tools/auto_update.py`의 `PROJECTS[yt]` note에 하드코딩돼 있던 `정본 v1.6.75`를 **`v1.6.74`**로 수정했습니다.
- v1.6.75는 Drive·로컬(`downloads/정본_v1.6.74.md`)·오사카 canon 어디에도 없는 판입니다(3중 일치 = v1.6.74, MD5 `69f78c6a9ddff00ec78d43c49c1f51e1`).
- 다음 자동 갱신부터 `data/live-status.json`의 프로젝트 카드에도 v1.6.74가 실립니다(이번 판에서 함께 갱신).

## 2. 드라뮤비 예고편 링크 — `ejEvjqSScok`(비공개) → `KJ2nh9RzPaE`

- `ejEvjqSScok`는 oEmbed **403**·watch 페이지 비공개 화면으로 확인된 죽은 링크입니다.
- 공개 확인된 **`KJ2nh9RzPaE`**(v12c · 12-11 11:11 업로드 · 채널 `/shorts` 공개 목록에 노출)로 교체했습니다.
  - `index.html` 드라뮤비 카드의 「예고편 바로보기」 링크
  - 카드 meta — 12-11 공개 · 채널 공개 목록 확인 · 이전 예고편 `TwVLmWOF2cQ`는 목록 밖 링크 열람
  - `system[]`의 「유튜브 업로드」 현행 행
- 12-11 02:50 변경 이력 문장은 사실 보존을 위해 그대로 두고, 끝에 “이후 비공개 전환 — 현행 공개분은 KJ2nh9RzPaE v12c” 각주를 붙였습니다.

## 3. 드라뮤비 RSS entry 0건 fallback

- 드라뮤비(`UCq7bPTAessrqfoc_80awzSw`)의 공개 RSS는 **200 응답에 entry 0건**입니다(3회 재조회 동일).
- `pull_yt_fallback()` 신설 — RSS가 비면 다음 순서로 보완합니다.
  1. 채널 공개 목록 `channel/{cid}/videos` · `channel/{cid}/shorts` HTML에서 `videoId` 수집(공개 목록 = `listed: true`)
  2. 각 영상 watch 페이지에서 제목·조회수·공개일 파싱(비공개·삭제면 제외)
  3. `fallback_ids`(KJ2nh9RzPaE · TwVLmWOF2cQ)는 공개 목록에 없어도 watch/oEmbed로 열리면 `listed: false`로 기록
  4. 가장 최근 공개 영상을 `latest`로, 나머지를 `recent`·`checked`로 남김
- 결과: `latest = KJ2nh9RzPaE`(조회 1, 2026-12-11), `checked = [KJ2nh9RzPaE(listed), TwVLmWOF2cQ(not listed, 조회 1, 2026-12-09)]`, `source = channel-html+oembed`.
- 화면 표에는 해당 채널에 **‘폴백’** 배지를 달아 RSS가 아닌 경로임을 드러냅니다.

## 4. SNS(`sns[]`) 연동 — 틱톡 · 인스타 · 페이스북 2페이지

`live-status.json`에 `sns[]`를 신설했습니다. **로그인 시도는 하지 않고 공개 응답만** 읽습니다.

| 계정 | 공개 경로 | 실측(12-13 00:34 KST) | status |
|---|---|---|---|
| 틱톡 `@pparkdoo` | 프로필 `__UNIVERSAL_DATA_FOR_REHYDRATION__` | 팔로워 2 · 게시물 13 · 좋아요 6 | `profile_public` |
| 인스타그램 `@pparkdoo` | og:description | 공개 접근 시 로그인 벽 | `blocked_login` |
| 페이스북 골프 `61596027586016` | `facebookexternalhit` UA og:description | 페이지 「골프, 기본이 전부다」 · 팔로워 4 | `profile_public` |
| 페이스북 꿀팁 `61596107832058` | 〃 | 페이지 「꿀팁, 일상, 캠핑, 가성비」 · 팔로워 1 | `profile_public` |

- 각 항목은 `ok` · `status` · `followers` · `posts` · `note`/`error`를 갖고, 한 계정이 막혀도 예외를 잡아 전체 갱신은 계속됩니다(크래시 0).
- 차단 상태에서 직전 수치가 있으면 `stale: true`로 붙입니다.
- 공개 페이지 `index.html`의 「자동 갱신 현황」에 **SNS 4계정 · 공개 상태** 그룹을 추가해 상태·팔로워·게시물 수를 보여줍니다.

## 5. 정적 실측표 → `live-status.json` 동적 렌더

- 성장 지표의 **6채널 실측표**(12-11 02:40 값 — 구독자 98명·총 조회 84,772회에서 멈춰 있던 구간)를 정적 HTML에서 걷어내고, 페이지가 열 때 `live-status.json`으로 그립니다.
  - `youtube[].stats` — 채널 about 페이지에서 구독자·공개 영상수·총 조회수(숫자 파싱: `1.4천`, `1.2만` 지원)
  - `youtube[].latest` — RSS 또는 폴백의 최신 공개(제목·링크·공개 시각)
  - 합계 행 — 구독자·총 조회·최신 공개 편수, 총 조회가 일부 채널 비공개면 “확인 N채널 합”으로 표기
- 같은 수치를 쓰던 카드(`채널 실측`)·시스템 행(`유튜브 업로드`)·⑥ 카드의 “현재 실측” 문장·4대 요약의 “최근 공개(6채널)” 카드와 기준 시각도 같은 값으로 갱신됩니다.
- 값을 못 읽으면 **—**로 두고 지어내지 않습니다.
- 12-13 00:34 KST 실측: 골프랩 41/39,253/44 · 꿀팁랩 45/47,465/109 · 1분회화 7/5,432/17 · 사운드랩 7/3,626/31 · 빳찌 1/3/5 · 드라뮤비 8/(채널 총 조회 비공개)/1 → **합계 구독자 109명·총 조회 95,779회(확인 5채널)·공개 207편**.

## 6. 페이스북 실ID 링크

- `index.html`의 페북 `search/pages?q=` 검색 URL 2건을 실제 페이지 ID URL로 교체했습니다.
  - 골프 → `https://www.facebook.com/profile.php?id=61596027586016`
  - 꿀팁 → `https://www.facebook.com/profile.php?id=61596107832058`

## 7. 버전

- `live-status.json` `version` **v3.9.30**
- 페이지 버전 **v7.2.3** (`<title>` · og:title · 푸터 · 변경 이력)

## 8. 검증

- `_dev/verify_v723_local.py` — 정적 검사(정본 표기 · 죽은 링크 0 · 페북 실ID · 동적 표 마크업 · SNS 블록)
- `_dev/verify_v723_live.py` — 배포 후 라이브 HTTP 200 · 라이브 JSON의 `sns`/`youtube[].stats` · 폴백 반영 확인
