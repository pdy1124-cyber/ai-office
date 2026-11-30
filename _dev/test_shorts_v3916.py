import re
import sys
import quickjs

# v3.9.16 검증 — STEP 1(AI 분석 버튼)과 STEP 2 사이 '슬림 광고 띠'
#   ① 자리 — AI 분석 버튼 < 광고(#affBox) < STEP 2(#photoFlowArea)
#   ② 마크업 — 배너 2개(320×100 · 680×140) + 모바일 래퍼 · 1줄 폴백 배너 · 특가 5칩(링크 5종 그대로)
#   ③ CSS — 특가가 2열 그리드가 아니라 가로 1줄 스크롤(flex·nowrap·overflow-x:auto) 칩
#   ④ fitDyn() — 폭과 78px 중 빡빡한 쪽으로 축소(모바일 350 → 250×78 · 데스크톱 600 → 379×78 · 숨은 프레임 건너뜀)
#   ⑤ 보존 — 쿠팡 배너 ID 1060863/1060865 · 특가 URL 5종 · 대가성 문구 원문
#   ⑥ 타임아웃 개선(추가 지시) — 사진 모드·재동기화 모델당 25초/전체 90초 · 큰 영상만 120초/4분 ·
#      모델 체인 3.8-flash → 3.5-flash-lite → 3.6-flash · generationConfig maxOutputTokens 2048
html_path = sys.argv[1] if len(sys.argv) > 1 else 'shorts.html'
html = open(html_path, encoding='utf-8').read()
src = re.findall(r'<script[^>]*>(.*?)</script>', html, re.S)[0]

log = []


def check(name, ok, detail=''):
    log.append(('PASS' if ok else 'FAIL') + ' ' + name + ((' :: ' + str(detail)) if detail and not ok else ''))


# ── ① 자리 ──
ai_idx = html.index('id="aiBtn"')
aff_idx = html.index('id="affBox"')
flow_idx = html.index('id="photoFlowArea"')
check('[위치] AI 분석 버튼 < 광고 띠 < STEP 2', ai_idx < aff_idx < flow_idx,
      (ai_idx, aff_idx, flow_idx))
p0_idx = html.index('id="p0"')
p1_idx = html.index('id="p1"')
check('[위치] 광고 띠가 1번 탭(#p0) 안', p0_idx < aff_idx < p1_idx)
check('[위치] 광고 띠가 STEP 1 카드가 끝난 뒤(aiStatus 다음)',
      html.index('id="aiStatus"') < aff_idx)

# ── ② 마크업 ──
block = html[aff_idx - 400: html.index('<div class="card"', flow_idx)]
check('[마크업] 모바일 배너 320×100 id=1060865',
      'id=1060865' in block and 'width="320" height="100"' in block)
check('[마크업] 데스크톱 배너 680×140 id=1060863',
      'id=1060863' in block and 'width="680" height="140"' in block)
check('[마크업] 모바일 배너 래퍼(.dyn-m-wrap) 있음', 'class="dyn-m-wrap"' in block)
check('[마크업] 1줄 폴백 배너(.dyn-fb) 있음', 'class="dyn-fb"' in block and 'dynFb' in block)
check('[마크업] 특가 타일 4개(v3.9.23 — 쿠팡·네이버·알리·아고다)', block.count('class="aff-tile"') == 4, block.count('class="aff-tile"'))
tiles_html = block[block.index('class="aff-tiles"'): block.index('class="aff-note"')]
check('[마크업] 부연설명(<small>) 없이 이름만', '<small>' not in tiles_html and tiles_html.count('<b>') == 4, tiles_html.count('<small>'))
check('[마크업] 헤더 한 줄(제목 + 쿠팡·네이버·알리·아고다·광고)',
      '🛒 오늘의 특가 바로가기' in block and '쿠팡 · 네이버 · 알리' in block)
check('[마크업] 대가성 문구 원문 보존',
      '이 페이지는 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다. '
      '알리익스프레스·네이버 쇼핑커넥트 링크도 같은 방식으로 수수료를 받습니다.' in block)
check('[마크업] 이전 2~3줄 카드 클래스(.aff-tile.wide) 제거', 'aff-tile wide' not in block)

URLS = ['https://link.coupang.com/a/i5P7IOoDNk',
        'https://cshop.naver.com/gaekkul_shop',
        'https://s.click.aliexpress.com/e/_c4UG8Nfr']
check('[마크업] 특가 URL 3종 그대로(쿠팡·네이버·알리 천원샵)', all(u in block for u in URLS),
      [u for u in URLS if u not in block])
check('[마크업] 뺀 링크(알리 초이스·한국배송)는 마크업에 없음',
      'e/_c4tN1lfn' not in block and 'e/_c2wfApfX' not in block)
check('[마크업] 3칩 라벨·순서 그대로(쿠팡 → 네이버 → 알리)',
      all(t in block for t in ('쿠팡 골드박스', '네이버 개꿀쇼핑', '알리 천원샵')) and
      block.index('쿠팡 골드박스') < block.index('네이버 개꿀쇼핑') < block.index('알리 천원샵'))

# ── ③ CSS ──
css = html[html.index('<style>'): html.index('</style>')]
tiles_css = re.search(r'\.aff-tiles \{([^}]*)\}', css).group(1)
check('[CSS] 특가 = grid 아님(1줄 flex · flex-wrap)', 'grid-template-columns' not in tiles_css and 'display:flex' in tiles_css and 'flex-wrap:wrap' in tiles_css)
check('[CSS] 스크롤로 숨기지 않음(overflow-x:auto · nowrap 없음)', 'overflow-x' not in tiles_css and 'nowrap' not in tiles_css)
tile_css = re.search(r'\.aff-tile \{([^}]*)\}', css).group(1)
check('[CSS] 칩 = 390px 2×2(flex:1 1 calc(50% - 3px) · nowrap)', 'flex:1 1 calc(50% - 3px)' in tile_css and 'white-space:nowrap' in tile_css)
check('[CSS] 칩 높이 슬림(padding 4px 8px · 11px)', 'padding:4px 8px' in tile_css and 'font-size:11px' in re.search(r'\.aff-tile b \{([^}]*)\}', css).group(1))
note_css = re.search(r'\.aff-note \{([^}]*)\}', css).group(1)
check('[CSS] 대가성 문구 = 얇은 9.5px 1블록', 'font-size:9.5px' in note_css and 'margin:5px 0 0' in note_css)
aff_css = re.search(r'\n  \.aff \{([^}]*)\}', css).group(1)
check('[CSS] 광고 띠 여백 슬림(padding 8px 10px 7px)', 'padding:8px 10px 7px' in aff_css)
check('[CSS] 폴백 배너 1줄(nowrap + ellipsis)', 'white-space:nowrap' in re.search(r'\.dyn-fb \{([^}]*)\}', css).group(1))
check('[CSS] 모바일/데스크톱 프레임 분기 유지',
      '@media (min-width:560px)' in css and '.aff-dyn .dyn-m-wrap { display:none; }' in css)

# ── ④ fitDyn() 단위 검증 (quickjs · 최소 DOM 스텁) ──
fn = re.search(r'(const DYN_MAX_H = \d+;[^\n]*\nfunction fitDyn\(\) \{.*?\n\})', src, re.S)
check('[JS] DYN_MAX_H 상수 + fitDyn() 추출', bool(fn))
const = re.search(r'const DYN_MAX_H = (\d+);', src)
check('[JS] 배너 최대 높이 78px', const and const.group(1) == '78', const and const.group(1))
check('[JS] 두 프레임(320×100 · 680×140) 모두 축소', bool(fn) and "'dynM', 320, 100" in fn.group(1) and "'dynP', 680, 140" in fn.group(1))
check('[JS] 숨은 프레임은 건너뜀(offsetParent)',
      bool(fn) and 'offsetParent === null' in fn.group(1))

if fn:
    harness = fn.group(1) + r'''
globalThis.__out = [];
function mkFrame(hidden) {
  const o = { style: {}, offsetParent: hidden ? null : { tag: 'div' } };
  const wrap = { style: {} };
  o.parentElement = wrap;
  return { f: o, wrap: wrap };
}
function run(avail, mobHidden, pcHidden) {
  const m = mkFrame(mobHidden), p = mkFrame(pcHidden);
  const box = { clientWidth: avail, id: 'affDyn' };
  globalThis.document = { getElementById: function (id) {
    if (id === 'affDyn') return box;
    if (id === 'dynM') return m.f;
    if (id === 'dynP') return p.f;
    return null;
  } };
  fitDyn();
  const num = s => s ? parseFloat(String(s).replace(/[^0-9.\-]/g, '')) : NaN;
  return {
    mT: m.f.style.transform || null, mW: m.wrap.style.width || null, mH: m.wrap.style.height || null,
    pT: p.f.style.transform || null, pW: p.wrap.style.width || null, pH: p.wrap.style.height || null,
    mS: m.f.style.transform ? num(m.f.style.transform.match(/scale\(([^)]+)\)/)[1]) : null,
    pS: p.f.style.transform ? num(p.f.style.transform.match(/scale\(([^)]+)\)/)[1]) : null,
  };
}
const mobile = run(350, false, true);      // 390px 폰 — 카드 안쪽 폭 350
const desktop = run(600, true, false);     // 데스크톱 카드 안쪽 폭 600
const narrow = run(80, false, true);       // 아직 좁음(숨은 패널) — 손대지 않음
globalThis.__out = [mobile, desktop, narrow];
'''
    ctx = quickjs.Context()
    ctx.eval(harness)
    n = ctx.eval('globalThis.__out.length')
    out = [ctx.eval(f'JSON.stringify(globalThis.__out[{i}])') for i in range(n)]
    import json
    out = [json.loads(x) for x in out]
    mob, desk, nar = out
    check('[fitDyn] 모바일 350px → 높이 78px', mob['mH'] == '78px', mob)
    check('[fitDyn] 모바일 배너 폭 250px(=320×0.78)', mob['mW'] == '250px', mob['mW'])
    check('[fitDyn] 모바일 배율 = 0.78', abs(mob['mS'] - 0.78) < 1e-9, mob['mS'])
    check('[fitDyn] 모바일은 데스크톱 프레임을 건드리지 않음', mob['pT'] is None and mob['pS'] is None, mob)
    check('[fitDyn] 데스크톱 600px → 높이 78px', desk['pH'] == '78px', desk)
    check('[fitDyn] 데스크톱 배율 = 78/140', desk['pS'] is not None and abs(desk['pS'] - 78 / 140) < 1e-9, desk['pS'])
    check('[fitDyn] 데스크톱 배너 폭 379px(=680×78/140)', desk['pW'] == '379px', desk['pW'])
    check('[fitDyn] 아주 좁으면(80px) 손대지 않음', nar['mT'] is None and nar['mH'] is None, nar)


# ── ⑥ 타임아웃·체인 개선 (v3.9.16) ──
def const_of(name):
    m = re.search(r'const ' + name + r' = (\d+);', src)
    return int(m.group(1)) if m else None

check('[타임아웃] 사진 모드 상한 25초(API_TIMEOUT_SHORT_MS)', const_of('API_TIMEOUT_SHORT_MS') == 25000, const_of('API_TIMEOUT_SHORT_MS'))
check('[타임아웃] 사진 모드 전체 예산 90초(AI_TOTAL_BUDGET_SHORT_MS)', const_of('AI_TOTAL_BUDGET_SHORT_MS') == 90000, const_of('AI_TOTAL_BUDGET_SHORT_MS'))
check('[타임아웃] 큰 영상 분석은 120초 유지', const_of('API_TIMEOUT_MS') == 120000, const_of('API_TIMEOUT_MS'))
check('[타임아웃] 영상 분석 전체 4분 유지', const_of('AI_TOTAL_BUDGET_MS') == 240000, const_of('AI_TOTAL_BUDGET_MS'))
check('[타임아웃] 25초 × 3모델 = 75초 < 90초 예산', 25000 * 3 <= 90000)
check('[타임아웃] 사진 모드는 shortMode 분기로 25초/90초',
      "const shortMode = mode === 'photo';" in src
      and 'timeoutMs: shortMode ? API_TIMEOUT_SHORT_MS : API_TIMEOUT_MS' in src
      and 'budgetMs: shortMode ? AI_TOTAL_BUDGET_SHORT_MS : AI_TOTAL_BUDGET_MS' in src)
check('[타임아웃] 2차 재동기화도 25초/90초',
      'timeoutMs: API_TIMEOUT_SHORT_MS, budgetMs: AI_TOTAL_BUDGET_SHORT_MS' in src)
check('[타임아웃] 상한 초과 시 같은 모델 재시도 없이 다음 모델로', "if (e.kind === 'timeout')" in src and '같은 모델 재시도 없이 다음 모델로' in src)
check('[체인] 2순위 = gemini-3.5-flash-lite(초고속)',
      re.search(r"const MODEL_CHAIN = \['gemini-3\.8-flash', 'gemini-3\.5-flash-lite', 'gemini-3\.6-flash'\]", src) is not None,
      re.search(r'const MODEL_CHAIN = [^\n]*', src).group(0))
check('[본문] generationConfig maxOutputTokens 2048', 'maxOutputTokens: 2048' in src)
check('[안내] 25초·75초·maxOutputTokens 안내', '사진 모드·재동기화는 모델당 25초' in html and '75초 안에' in html and 'maxOutputTokens 2048' in html)

# startElapsed — 짧은 상한은 초로 표기 (25초 → 최대 25초 소요, 120초 → 최대 2분 소요)
se = re.search(r'(function startElapsed\(st, label, maxMs\) \{.*?\n\})', src, re.S)
check('[경과] startElapsed 추출', bool(se))
if se:
    ctx2 = quickjs.Context()
    ctx2.eval(se.group(1) + "\nfunction labelOf(maxMs) {\n  const stTmp = { textContent: '' };\n  const stop = startElapsed(stTmp, '사진 분석 중...', maxMs);\n  stop();\n  return stTmp.textContent;\n}\nglobalThis.__labels = [labelOf(25000), labelOf(120000), labelOf(90000)];\n")
    labs = [ctx2.eval('globalThis.__labels[%d]' % i) for i in range(3)]
    check('[경과] 25초 상한 = 최대 25초 소요', '최대 25초 소요' in labs[0], labs[0])
    check('[경과] 120초 상한 = 최대 2분 소요', '최대 2분 소요' in labs[1], labs[1])
    check('[경과] 형식 초 경과 (최대 유지', '초 경과 (최대' in labs[0], labs[0])

# ── ⑤ 보존 · 버전 ──
check('[보존] 광고 스크립트 watchDynamicBanner 유지', 'function watchDynamicBanner' in src and 'affDyn' in src)
check('[보존] 폴백 판정 기준(로드 0회·높이 40 미만) 유지', 'loaded === 0' in src and 'height > 40' in src)
check('[보존] resize 시 재계산', "addEventListener('resize', fitDyn)" in src)
check('[보존] STEP 2 잠금·복사 기능 손대지 않음',
      'function flowGateOpen' in src and 'function copyAllCutPrompts' in src and 'function blockFlowCopy' in src)
check('[보존] 통영상 분할(v3.9.15) 유지', 'function splitRate' in src and 'function applySplitFromDuration' in src)
check('[버전] 사용설명서에 특가 띠 안내(v3.9.16 → v3.9.23 4칩 갱신)', '특가 바로가기 띠(v3.9.23)' in html and '특가 4칩(쿠팡 골드박스 · 네이버 개꿀쇼핑 · 알리 천원샵 · 아고다 숙소특가)' in html and 'STEP 1(AI 분석 버튼)과 STEP 2 사이' in html)

fail = [x for x in log if x.startswith('FAIL')]
for line in log:
    print(line)
print(f'-- {len(log) - len(fail)} PASS / {len(fail)} FAIL')
sys.exit(1 if fail else 0)
