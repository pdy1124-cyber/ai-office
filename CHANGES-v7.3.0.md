# ai-office v7.3.0 — 디자인 시스템 적용 (Linear DESIGN.md) (2026-12-14)

`VoltAgent/awesome-design-md`의 `design-md/linear.app/DESIGN.md`(name: `Linear-design-analysis`)를 선정해 현황판 전체에 적용한 판입니다. 기능·데이터·잠금 구조는 한 줄도 바꾸지 않고, 스타일 레이어만 추가했습니다.

## 1. 선정

- **선정본**: `design-md/linear.app/DESIGN.md` — 정보 밀도가 높은 대시보드에 맞는 유일한 "거의 검정 + 헤어라인 + 단일 강조색" 시스템.
- **이유**
  - 현황판은 이미 다크 캔버스다. Linear는 이 컬렉션에서 가장 어두운 캔버스(`#010102`)를 쓰는 제품군이라 정면 충돌 없이 그대로 얹힌다.
  - 위계를 그림자·글로우가 아니라 **서페이스 사다리 + 1px 헤어라인**으로 만든다. 카드가 30개 이상인 화면에서 발광 그림자를 걷어내는 것이 가장 큰 가독성 개선이었다.
  - **tabular 숫자 + 모노** 규격이 실측표(구독자·조회수·시간)에 그대로 맞는다.
  - `VERCEL`은 흰 캔버스, `Notion`은 일러스트·파스텔, `Stripe`는 그라디언트 중심이라 다크 무대 위에 얹기 어렵다.
- **핵심 토큰(적용값)**
  - 컬러: `canvas #010102` · `surface-1 #0f1011` · `surface-2 #141516` · `surface-3 #18191a` · `hairline #23252a` · `hairline-strong #34343a` · `ink #f7f8f8` · `ink-muted #d0d6e0` · `ink-subtle #8a8f98` · `accent #5e6ad2`(`hover #828fff`) · `success #27a644`
  - 타이포: 본문 400 / 제목 600, 디스플레이 자간 −0.022em, 라벨(eyebrow) +0.12em 대문자, 메타 10~11px, 숫자 tabular
  - 표면·보더: 카드 `surface-1` + `1px hairline`, 내부 카드 `surface-2`, 그림자 없음(상단 1px 인셋 하이라이트만)
  - 여백: 4px 배수, 카드 내부 12~16px, 섹션 간 16~28px
  - 반경: 카드 12px · 무대 16px · 버튼/입력 8px · 배지 999px

## 2. 무엇을 바꿨나

전부 `index.html`의 `<style>` 끝에 붙인 **디자인 레이어**(`_dev/design/design_layer.css`, `_dev/design/apply_layer.py`로 재삽입) 한 블록입니다.

1. **캔버스**: `body`의 3중 라디얼 그라디언트를 제거하고 `#010102` 단색으로. 페이지 자체가 여백이 된다.
2. **서페이스 사다리**: `.panel .quick .prev .appr .flow .kpi .card .tl .stack .lockbox` 및 내부 카드(`.pcard .arow .fstep .ditem .feed-row .op .tm .gcard .tool`)를 `surface-1`/`surface-2` + 헤어라인으로 평평하게. `--shadow` 토큰도 1px 그림자로 교체.
3. **장식 제거**: 카드 상단 그라디언트 룰 → 헤어라인, KPI 상단 색 띠 → 34px 짧은 강조 룰, 잠금·미리보기 플래시의 글로우 → 1px 링.
4. **색 예산**: `--blue/--teal/--purple/--yellow`는 삭제하지 않고 **기능색**으로만 남겼습니다(채널·담당 식별, 대기/완료 상태). 채워진 면·그라디언트 대신 아이콘 테두리·2px 룰·상태 점으로 사용. 상태 배지(`.tag .pb .bdg .st .dchip .lock-badge .pc-*`)는 `surface-2 + hairline + ink-subtle` 기본형으로 통일.
5. **타이포**: 제목 750~800 웨이트 → 600, 자간 −0.012~−0.022em, 라벨은 대문자 +0.12em. 본문 최소 크기 10~11px로 상향, 보조 텍스트 색을 `#8a8f98`/`#7d838d`로 올려 AA 대비 확보. 숫자는 전역 `tabular-nums`, 코드·핸들·ID는 모노.
6. **표**: `gx-tab`·`pv-tbl` 헤더를 `surface-2` + 대문자 트래킹으로, 행 구분은 헤어라인, 행 hover는 `surface-2`.
7. **성장 지표 보고서(gx-)**: 흰 바탕 시트 → 다크 서페이스(16px 반경, 헤어라인). 카드 `surface-2`, 표 헤더/푸터 `surface-2`, 상태 플래그는 라벤더/앰버/그린 저채도 틴트.
8. **무대**: `.scene`을 16px 반경 + 헤어라인 프레임으로(제품 스크린샷 패널처럼). HUD·말풍선·이름표·CEO 데스크는 `rgba(10,11,12,.86)` + 헤어라인으로 정리.
9. **버튼·탭·칩**: 8px 반경, `surface-2` 기본 / `--accent` 주 버튼 / 선택 상태는 `surface-3 + 1px 링`. 포커스는 라벤더 2px.
10. **모바일**: 560px 이하에서 바로가기 섹션의 중복 안내문(상단 태그와 같은 문장)을 숨기고, 최상단 공지 바를 압축. 정보 손실 없음(태그에 동일 문구 유지).

## 3. 유지 확인 (회귀)

- 디자인 적용 전 파일(`_dev/design/index.before.html`)과 렌더 결과 비교:
  - DOM 개수 동일 — 도구 9 · 유튜브 6 · 블로그 3 · SNS 4 · 칩 21 · 스테이션 8 · 부스 4 · KPI 4 · 미리보기 29 · 결재 7단계 · 실측표 13행 · 지침 6 · 툴 8 · 파이프 7 · 승인 5
  - 렌더 텍스트 diff 0건(라이브 시계·화면 갱신 시각 제외), 모바일은 위 10번의 중복 문장만 제외
- 기능 회귀 **56/56 PASS** (`_dev/design/verify_func.py`)
  - 승인 모달 열림/닫힘, 미리보기 섹션 이동+강조, 멤버 패널, 결재라인 시뮬레이터(새 오더·자동 순환), 잠금 영역(틀린 비밀번호 → 오류 문구 + 본문 잠김 유지), `data/live-status.json` 실측값 렌더(37,774 / 52,548)
  - 콘솔 에러 0 · HTTP 4xx/5xx 0 · 문서 가로 넘침 0 (1440px / 390px)
- `_tools/auto_update.py`는 손대지 않았습니다(데이터 JSON 스키마·마크업 id 불변).

## 4. 웹 템플릿(링크 허브 · 특가 허브)

`links.html` · `deals.html`에도 같은 시스템의 축약 레이어를 넣었습니다(`_dev/design/template_layer.css`).

- 캔버스 `#010102`, 카드 `surface-1` + 헤어라인 12px, 그림자·블러 제거, `--r` 21/18 → 12.
- 브랜드 배지(유튜브·네이버·인스타·스레드·틱톡·블로거·티스토리)는 **도착지 식별색**이라 색은 유지하고 그라디언트만 단색으로 펐습니다.
- 공지 바(뮤즈 초대·피클 본캐)는 현황판과 같은 좌측 2px 색 룰 + 헤어라인 카드로 통일.
- **쿠팡 골드박스 히어로는 그대로** — 대표 수익 CTA라 색 강조를 유지하고 바깥 오렌지 글로우만 걷어냈습니다.
- 검증: 링크 31/17개·카드 27/15개·href 문자열 동일(링크 대상 불변), 1440/390 가로 넘침 0, 콘솔·404 0 — 32/32 PASS (`_dev/design/verify_subpages.py`).

## 5. 파일

- `index.html` — 디자인 레이어 삽입, 버전·title·og 갱신, footer 이력 1건 추가
- `links.html` · `deals.html` — 템플릿 레이어 삽입
- `_dev/design/design_layer.css` — 적용한 디자인 레이어 원본(재삽입용)
- `_dev/design/apply_layer.py` — 레이어 삽입 스크립트(중복 삽입 방지)
- `_dev/design/template_layer.css` · `apply_template.py` — 링크·특가 허브용 축약 레이어와 삽입 스크립트
- `_dev/design/verify_subpages.py` — 링크·특가 허브 검증
- `_dev/design/verify_func.py` · `metrics.py` · `compare_text.py` · `scanshots.py` — 회귀·시각 검증 스크립트
