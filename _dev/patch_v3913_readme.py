import io

p = 'README.md'
t = io.open(p, encoding='utf-8').read()
orig = t

def sub(old, new, cnt=1, label=''):
    global t
    n = t.count(old)
    if n < 1:
        print('MISS', label or old[:60]); return 0
    t = t.replace(old, new, cnt)
    print('OK  ', label or old[:60], '(%d)' % min(n, cnt))
    return 1

# 머리말 요약
sub('(v3.9.12 · 피클 5계정)',
    '(v3.9.13 · 피클 5계정)', 1, '머리말 버전')
sub('· 모바일 전체 프롬프트 복사 수정 · 120초 타임아웃 폴백)',
    '· 모바일 전체 프롬프트 복사 수정 · 120초 타임아웃 폴백 · 네트워크(Failed to fetch) 자동 재시도·모델 폴백)', 1, '머리말 기능')

# 새 섹션 (v3.9.12 위에)
section = '''## v3.9.13 네트워크 끊김(Failed to fetch) 자동 재시도 · 모델 폴백 — `shorts.html` (2026-11-30)

모바일(삼성 인터넷)에서 사진 6장을 넣고 `✨ AI로 Flow 프롬프트 · 훅 자동 생성`을 눌렀을 때 `❌ 🌐 네트워크 요청이 막혔습니다 (Failed to fetch)`가 뜨며 **분석이 그 자리에서 중단**되던 문제를 고쳤습니다. `requestGeminiSmart()`가 **503·429·타임아웃은 재시도·폴백**했지만, **`e.kind === 'network'`만은 `throw e;` 로 즉시 끝냈기** 때문입니다.

| 항목 | 처리 |
|---|---|
| ① 같은 모델 재시도 | `e.kind === 'network'` 면 **1.5초 후 그 모델에서 1회 더** 시도합니다(`NET_RETRY_DELAY_MS = 1500` · 모델당 `NET_RETRY_MAX = 1`). 상태줄 `⏳ 네트워크 불안정 — 1.5초 후 재시도 (gemini-3.8-flash · 1/1)` |
| ② 다음 모델로 폴백 | 재시도도 `network` 면 **다음 폴백 모델**(`gemini-3.8-flash → 2.5-flash → 2.5-flash-lite → 2.0-flash`)로 넘어가 다시 시도합니다. 상태줄 `🔁 다음 모델로 재시도 — gemini-3.8-flash 네트워크 실패, gemini-2.5-flash(으)로 넘어갑니다` · 재시도 중에는 `🌐 네트워크 재시도 — {모델} 사진 분석 중...` |
| ③ 마지막 에러 | **네 모델이 전부** 네트워크로 실패했을 때만 `🌐 네트워크 요청이 계속 막혔습니다 (Failed to fetch) — …모두 실패했습니다. …① Wi-Fi·모바일 데이터를 껐다 켜고 ② 페이지를 https://pdy1124-cyber.github.io/ai-office/shorts.html 로 다시 열고 ③ 다시 눌러 주세요. (넣어 둔 사진은 그대로 남아 있습니다)` — 사진은 보존되고 버튼도 다시 눌립니다 |
| ④ 유지(회귀) | 503·429 혼잡 재시도(1.5초 → 3초, 최대 3회), 404·not found 모델 폴백, 120초 타임아웃 → 다음 모델, 401·400 즉시 안내, `requestGemini()`의 `kind` 분류(timeout·network·http·parse)는 그대로 |
| ⑤ 모델 URL 점검 | `MODEL_CHAIN` 4개 모델 모두 `https://generativelanguage.googleapis.com/v1beta/models/{모델}:generateContent?key={키}` 형식(모델명 `encodeURIComponent`, 키 인코딩) — `apiUrl()` 단위 검증 포함 |
| ⑥ 안내 | 사용설명서에 `🌐 네트워크가 끊겨도(Failed to fetch) … 1.5초 후 그 모델에서 한 번 더, 그래도 안 되면 다음 모델로` 항목 추가 |
| 버전 | `index.html` v3.9.13(타이틀·설명·og·상단 버전줄·바로가기 문구·업데이트 내역) / `README.md` / `shorts.html` 동일 기능 |
| 검증 | `_dev/test_shorts_v3913.py` 11건 + 마크업 8건 PASS(quickjs — network 1회 재시도 성공 · network 2회 → 다음 모델 · 3번째 모델까지 · 네 모델 전부 실패 시에만 에러 · 503/404/401 회귀 · network+503 혼합 · 사진 6장 실제 시나리오 · apiUrl 형식) + 기존 회귀 6종(`test_shorts.py` 18 · `test_shorts_3d.py` 22 · `test_shorts_flowall.py` 13 · `test_shorts_v3910.py` 26 · `test_shorts_v3911.py` 28 · `test_shorts_v3912.py` 24) 전부 PASS + 라이브(GitHub Pages) fetch 스텁 검증 |

'''
sub('## v3.9.12 사진 모드 동선 재배치', section + '## v3.9.12 사진 모드 동선 재배치', 1, 'v3.9.13 섹션')

# 기능 표 — Gemini 혼잡·한도 행
sub('| Gemini 혼잡·한도 | `HTTP 503`(high demand)·`429`는 1.5초·3초 쉬고 **최대 3회 자동 재시도**',
    '| Gemini 혼잡·한도 | `HTTP 503`(high demand)·`429`는 1.5초·3초 쉬고 **최대 3회 자동 재시도**', 1, '확인(변경 없음)')

# 기능 표에 네트워크 행을 혼잡 행 뒤에 추가
old_row_end = '401·400은 즉시 안내 |\n'
if old_row_end in t:
    t = t.replace(old_row_end,
        '401·400은 즉시 안내 |\n'
        '| Gemini 네트워크 끊김 (v3.9.13) | `Failed to fetch`(`e.kind=\'network\'`)도 **1.5초 후 같은 모델 1회 재시도** → 그래도 끊기면 **다음 모델로 폴백**(`gemini-3.8-flash → 2.5-flash → 2.5-flash-lite → 2.0-flash`) · 상태줄 `⏳ 네트워크 불안정 — 1.5초 후 재시도` / `🔁 다음 모델로 재시도` · 네 모델이 모두 끊겼을 때만 회선 점검 안내(사진은 보존) |\n',
        1)
    print('OK   기능 표 네트워크 행')
else:
    print('MISS 기능 표 네트워크 행')

io.open(p, 'w', encoding='utf-8').write(t)
print('changed:', orig != t)
