"""v3.9.20 실브라우저 검증 — 특가 3칩(쿠팡 골드박스 · 네이버 개꿀쇼핑 · 알리 천원샵)이
모바일 390px에서 가로 스크롤 없이 한 줄에 다 보이는지 Chromium 으로 실측한다.

① 칩 개수 3 · 순서(쿠팡 → 네이버 → 알리) · 부연설명(<small>) 없음
② .aff-tiles 가로 스크롤 없음(scrollWidth == clientWidth) · 문서 전체 가로 스크롤 없음
③ 390 / 375 / 360px = 3칩 1줄(같은 y) · 글자 잘림 0
④ 320px = 자동 2줄(칩이 숨어 사라지지 않음 — wrap 동작)
⑤ 광고 띠 높이(v3.9.19 5칩 스크롤 대비 늘지 않음) + 스크린샷 저장

사용: python3 _dev/browser_verify_chips_v3920.py [url|file] [출력폴더]
"""
import json
import os
import sys
from playwright.sync_api import sync_playwright

TARGET = sys.argv[1] if len(sys.argv) > 1 else os.path.abspath('shorts.html')
URL = TARGET if TARGET.startswith('http') else 'file://' + os.path.abspath(TARGET)
OUT = sys.argv[2] if len(sys.argv) > 2 else '_dev/_verify_v3920/after'
BLOCK_HTTP = not URL.startswith('http')      # 로컬 파일 검증 때는 배너 iframe 요청을 막아 빠르게
os.makedirs(OUT, exist_ok=True)

WIDTHS = [390, 375, 360, 320, 768]
report = []


def log(name, ok, detail=''):
    report.append((name, ok, detail))
    print(('PASS ' if ok else 'FAIL ') + name + ((' :: ' + str(detail)) if detail != '' else ''))


MEASURE = """() => {
  const box = document.querySelector('.aff-tiles');
  const cs = getComputedStyle(box);
  const rb = box.getBoundingClientRect();
  const aff = document.querySelector('#affBox').getBoundingClientRect();
  const tiles = [...box.querySelectorAll('.aff-tile')].map(a => {
    const b = a.getBoundingClientRect();
    const t = a.querySelector('b');
    return {text: a.innerText.trim(), x: Math.round(b.x), y: Math.round(b.y),
            w: +(b.width.toFixed(1)), h: +(b.height.toFixed(1)), right: +(b.right.toFixed(1)),
            clipped: t.scrollWidth > t.clientWidth + 1, smalls: a.querySelectorAll('small').length,
            href: a.getAttribute('href')};
  });
  return {viewport: innerWidth, boxW: +rb.width.toFixed(1), boxH: +rb.height.toFixed(1),
          scrollW: box.scrollWidth, clientW: box.clientWidth,
          hasHScroll: box.scrollWidth > box.clientWidth + 1,
          flexWrap: cs.flexWrap, overflowX: cs.overflowX, gap: cs.gap,
          affH: +aff.height.toFixed(1), tileCount: tiles.length,
          docHScroll: document.documentElement.scrollWidth > document.documentElement.clientWidth + 1,
          tiles};
}"""

results = {}
with sync_playwright() as p:
    browser = p.chromium.launch()
    for w in WIDTHS:
        ctx = browser.new_context(viewport={'width': w, 'height': 844}, device_scale_factor=2)
        page = ctx.new_page()
        if BLOCK_HTTP:
            page.route(lambda u: u.startswith('http'), lambda r: r.abort())
        page.goto(URL, wait_until='load')
        page.wait_for_timeout(1200)
        info = page.evaluate(MEASURE)
        results[w] = info
        el = page.query_selector('#affBox')
        el.scroll_into_view_if_needed()
        page.wait_for_timeout(200)
        el.screenshot(path=os.path.join(OUT, f'aff_{w}.png'))
        shots = page.screenshot(path=os.path.join(OUT, f'page_{w}.png'), full_page=False)
        ctx.close()
    browser.close()

base = results[390]
labels = [t['text'] for t in base['tiles']]
log('390px 칩 3개', base['tileCount'] == 3, labels)
log('390px 순서 = 쿠팡 → 네이버 → 알리',
    labels == ['🟠 쿠팡 골드박스', '🟢 네이버 개꿀쇼핑', '🟧 알리 천원샵'], labels)
log('390px 부연설명(<small>) 0개', all(t['smalls'] == 0 for t in base['tiles']))
log('390px .aff-tiles 가로 스크롤 없음', not base['hasHScroll'], f"scrollW={base['scrollW']} clientW={base['clientW']}")
log('390px 문서 전체 가로 스크롤 없음', not base['docHScroll'])
log('390px 3칩이 같은 줄(1줄)', len({t['y'] for t in base['tiles']}) == 1, [t['y'] for t in base['tiles']])
log('390px 글자 잘림 없음', not any(t['clipped'] for t in base['tiles']))
log('390px 칩 높이 슬림(≤26px)', base['boxH'] <= 26, base['boxH'])
log('390px 띠 전체 높이(v3.9.19 178.2px 이하)', base['affH'] <= 178.2, base['affH'])

for w in (375, 360):
    r = results[w]
    log(f'{w}px 3칩 1줄 · 스크롤 없음 · 잘림 없음',
        len({t['y'] for t in r['tiles']}) == 1 and not r['hasHScroll']
        and not any(t['clipped'] for t in r['tiles']), f"hScroll={r['hasHScroll']}")

r320 = results[320]
log('320px 칩 3개 모두 표시(자동 wrap · 스크롤 없음)',
    r320['tileCount'] == 3 and not r320['hasHScroll'], f"rows={len({t['y'] for t in r320['tiles']})}")

log('링크 3종 그대로',
    [t['href'] for t in base['tiles']] == ['https://link.coupang.com/a/i5P7IOoDNk',
                                          'https://cshop.naver.com/gaekkul_shop',
                                          'https://s.click.aliexpress.com/e/_c4UG8Nfr'],
    [t['href'] for t in base['tiles']])

open(os.path.join(OUT, 'report.json'), 'w', encoding='utf-8').write(
    json.dumps({'target': URL, 'results': results}, ensure_ascii=False, indent=1))
n_fail = sum(1 for _, ok, _ in report if not ok)
print(f'-- {len(report) - n_fail} PASS / {n_fail} FAIL · 스크린샷 {OUT}')
sys.exit(0 if n_fail == 0 else 1)
