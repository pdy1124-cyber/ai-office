# ai-office DESIGN — Linear 시스템 적용본 (2026-12-14)

이 저장소는 [`VoltAgent/awesome-design-md`](https://github.com/VoltAgent/awesome-design-md)의 **`design-md/linear.app/DESIGN.md`**(`Linear-design-analysis`)를 디자인 기준으로 씁니다. 이 문서는 그중 이 사이트에 실제로 적용한 값만 남긴 것입니다. 원본 전체(마케팅 페이지 기준 타이포 스케일·컴포넌트 목록)는 위 저장소를 보세요.

## 왜 Linear인가

- 현황판은 **다크 캔버스 + 카드 30개 이상 + 실측 숫자 표**다. Linear는 이 컬렉션에서 캔버스가 가장 어둡고(`#010102`), 위계를 그림자가 아니라 **서페이스 사다리 + 1px 헤어라인**으로 만든다. 정보 밀도가 높은 화면에 그대로 맞는다.
- 숫자를 **tabular-nums + 모노**로 다루는 규격이 구독자·조회수·시간 표에 필요하다.
- 후보 비교: `vercel`(흰 캔버스), `notion`(파스텔 카드·일러스트), `stripe`(그라디언트 메시), `sentry`(일러스트·라임) — 모두 무대(영상 히어로) 위에 얹었을 때 색이 충돌한다.

## 토큰

| 역할 | 값 |
|---|---|
| canvas | `#010102` |
| surface-1 / 2 / 3 | `#0f1011` / `#141516` / `#18191a` |
| hairline / strong | `#23252a` / `#34343a` |
| ink / muted / subtle / tertiary | `#f7f8f8` / `#d0d6e0` / `#8a8f98` / `#7d838d` |
| accent / hover | `#5e6ad2` / `#828fff` |
| success | `#27a644` |
| 반경 | 카드 `12px` · 무대 `16px` · 버튼·입력 `8px` · 배지 `999px` |
| 그림자 | 없음(상단 1px 인셋 하이라이트만) |
| 본문 / 제목 | 400 / 600, 자간 `-0.012em` ~ `-0.022em` |
| 라벨(eyebrow) | 10px 600, 대문자, 자간 `+0.12em` |
| 숫자 | 전역 `tabular-nums`, ID·핸들·코드는 모노 |

## 규칙

1. **바탕은 평평하게.** 대기 그라디언트·글로우 그림자를 쓰지 않는다. 위계는 surface-1 → 2 → 3 사다리와 헤어라인으로만.
2. **강조색은 라벤더 하나.** 채널·담당 구분색(`--blue/--teal/--purple/--yellow/--pink`)은 기능색이다 — 채워진 면이나 그라디언트로 쓰지 않고 **아이콘 테두리 · 2px 룰 · 상태 점**으로만.
3. **상태 배지**는 기본 `surface-2 + hairline + ink-subtle`. 경고만 앰버 텍스트 틴트, 완료는 그린 텍스트 틴트.
4. **표**는 헤더 `surface-2` + 대문자 트래킹, 행 구분 헤어라인, hover `surface-2`, 숫자는 우측 정렬 + tabular.
5. **버튼**: 기본 `surface-2` + `hairline-strong`, 주 동작 `accent`, 선택 상태는 `surface-3` + 1px 링. 포커스는 라벤더 2px.
6. **모바일 390px**에서 가로 넘침 0을 유지한다. 중복 문장은 숨기되 정보는 태그에 남긴다.

## 적용 위치

- 실제 CSS: `index.html`의 `<style>` 끝, `/* >>> DESIGN SYSTEM LAYER (Linear · VoltAgent/awesome-design-md) >>> */` … `/* <<< DESIGN SYSTEM LAYER <<< */` 블록.
- 원본·재삽입: `_dev/design/design_layer.css` 를 고친 뒤 `python3 _dev/design/apply_layer.py` (중복 삽입 방지).
- 웹 템플릿(`links.html` · `deals.html`): `_dev/design/template_layer.css` 를 고친 뒤 `python3 _dev/design/apply_template.py`. 같은 토큰의 축약본이며, 브랜드 배지는 색만 유지하고 그라디언트를 편다.
- 검증: `_dev/design/verify_func.py`(기능 56체크) · `metrics.py`/`compare_text.py`(적용 전후 개수·텍스트 diff) · `scanshots.py`(390/1440 스크린샷).
- 이력: `CHANGES-v7.3.0.md`.
