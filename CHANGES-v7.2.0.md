# ai-office v7.2.0 — 잠금 영역에 Park Lab 앱 현황 · 권한 모드(VIP 무료 보안키) (2026-12-12)

대표 지시 「우리 현황판에 권한 모드 넣어서 붙여」(쩡이 경유) 반영판입니다.
두 기능 모두 **비밀번호 잠금 팀 영역(`#corp` → `#lockBody`)** 안에만 있습니다.

## 1. Park Lab 앱 현황 (`#plabSec`)

- 카드 2장 — **Park Lab 3-in-1 아케이드** · **씬샷(SceneShot) AI 카메라**.
- 저장소·공개 문서에서 **확인된 값만** 적었습니다.
  - Park Lab 3-in-1 아케이드: 패키지 `com.parklab.minigame3` · 미니게임 3종 · 무료 + AdMob(배너·보상형·전면) · 광고 제거 인앱결제 · 개인정보처리방침 시행 2026-12-12(`parklab-arcade-privacy.html`).
  - 씬샷(SceneShot) AI 카메라: 공개 저장소 6곳(`gh repo list`, 2026-12-12)과 현황판 어디에도 자료가 없어 출시·빌드·갱신을 모두 **미확인**으로 표기했습니다.
- 빌드 번호·스토어 링크·업데이트 주기는 확인된 자료가 없어 **미확인 / 미정**으로 남겼습니다(수치를 지어내지 않음).

## 2. 권한 모드 — VIP 무료 보안키 (`#vipSec`)

- **키 만들기**: `crypto.getRandomValues` + rejection sampling(240 이상 버림)으로 편향 없이 `PLV-XXXX-XXXX-XXXX-XXXX` 20자(≈98비트, 0·O·1·I·L 제외 30자 집합)를 생성. 직접 입력도 가능.
- **해시 변환**: `crypto.subtle.digest('SHA-256', …)` → hex 64자. 정규화는 `trim + 대문자`.
- **원클릭 복사**: 평문 키(전달용)와 SHA-256 해시 각각 별도 복사 버튼.
- **목록 관리**: 라벨·적용 앱(Park Lab / 씬샷 다중 선택)·메모로 새 해시 추가, **폐기(revoke)/복구**, 삭제. 목록에는 해시 **일부(앞 10자…뒤 4자)** 만 보입니다.
- **이벤트 할인가**: 앱별 `광고 제거` · `전 기능 해금` 가격과 이벤트 이름·기간을 편집(초기값은 `null` = 미정).
- **내보내기**: 갱신된 `vip-keys.json` **복사 · 다운로드** + **GitHub 편집 바로가기**(`/edit/main/vip-keys.json`). 현황판은 저장소에 직접 쓰지 않습니다(토큰 없음) — 붙여 넣고 커밋하면 배포본에 반영됩니다.

## 3. `vip-keys.json` (저장소 루트, 신규)

```json
{
  "schema": "parklab-vip-keys/1",
  "algo": "SHA-256",
  "normalize": "trim+uppercase",
  "apps": [{ "id": "parklab-arcade", "package": "com.parklab.minigame3" },
           { "id": "sceneshot", "package": null }],
  "event": { "currency": "KRW", "prices": { "parklab-arcade": { "adRemove": null, "fullUnlock": null } } },
  "grants": []
}
```

- 앱 쪽 규격: 입력 키를 `trim + 대문자`로 정규화 → SHA-256(hex 소문자 64자) → `grants[].hash` 비교. `status === "active"` 이고 `apps`에 앱 id가 있으면 **광고 제거 + 전 기능 해금**.
- 초기 파일의 `grants` 는 빈 배열입니다(아직 발급한 키 없음). 가격은 `null`(미정)입니다.

## 4. 보안

- 평문 키는 **화면 메모리에만** 있습니다. 다시 잠그기 · 15분 유휴 자동 잠금 · 새로고침 시 즉시 지워집니다.
- 내보내기 함수는 해시·라벨·앱·상태만 골라 담습니다(평문 필드 자체를 만들지 않음).
- 불러올 때 `hash` 가 hex 64자 형식이 아니면 **버립니다** — 평문·오타가 파일로 새지 않게 하는 방어선.
- `data/private-feed.enc.json` 구조·복호화 방식(PBKDF2 250,000회 + AES-256-GCM)은 그대로입니다.

## 5. 검증 (`_dev/verify_v720_local.py`, Playwright · PC 1440 / 모바일 390)

- **84항목 전부 PASS** — 잠금 전 공개 영역에 키 UI·이벤트 UI·섹션 렌더 0, 잠금 해제 후 두 섹션 표시, 생성 키 형식, **SHA-256 해시를 파이썬 `hashlib` 결과와 대조 일치**, 평문/해시 복사, 목록 추가·폐기·복구, 할인가 반영, 내보내기·다운로드 JSON에 **평문 키 0건**, 가로 넘침 0px(1440/1440 · 390/390), 콘솔·런타임 오류 0건, 네트워크 4xx/5xx 0건, 다시 잠그면 평문 소거.
- 잠금 해제 화면은 실제 비밀번호 대신 **브라우저 요청만 테스트 암호문으로 바꿔치기**해 재현했습니다(저장소 암호문·비밀번호 미사용).
- 스크린샷: `work/ai-office-vip-preview.png` · `work/ai-office-vip-preview-390.png`
