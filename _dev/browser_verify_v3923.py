"""v3.9.23 실브라우저 검증 (Playwright/Chromium) — 특가 4칩 2×2 레이아웃

① shorts.html / index.html 콘솔·페이지 에러 0
② 390px — 칩 4개가 2×2 두 줄로 전부 보이고 가로 스크롤·잘림 없음(.aff 안에 들어옴)
③ 375/360/320px — 가로 스크롤 0 · 칩 4개 모두 보임(2×2)
④ 768px — 560px 이상이므로 4칩 한 줄
⑤ 칩 링크 — 아고다 = click.linkprice.com/click.php?m=agoda&a=A100710839&l=0000 (shorts.html 지면 전용 코드)
⑥ 스크린샷 저장 (_dev/_verify_v3923 · 라이브는 live/)

사용: python3 _dev/browser_verify_v3923.py [url|file] [index]
"""
import json
import os
import sys
from playwright.sync_api import sync_playwright

TARGET = sys.argv[1] if len(sys.argv) > 1 else os.path.abspath('shorts.html')
URL = TARGET if TARGET.startswith('http') else 'file://' + TARGET
LIVE = TARGET.startswith('http')
OUT = '_dev/_verify_v3923/live' if LIVE else '_dev/_verify_v3923'
os.makedirs(OUT, exist_ok=True)
_ix = sys.argv[2] if len(sys.argv) > 2 else None
if _ix is None:
    _ix = ('https://pdy1124-cyber.github.io/ai-office/index.html' if LIVE else 'index.html')
INDEX_URL = _ix if _ix.startswith('http') else 'file://' + os.path.abspath(_ix)

report = []

BIN = '/workspace/.preview_bin/chrome-headless-shell-linux64/chrome-headless-shell'
LIBS = '/workspace/_browserlibs/root/usr/lib/x86_64-linux-gnu:/workspace/.preview_bin/libs/usr/lib/x86_64-linux-gnu'
LAUNCH = {}
if os.path.exists(BIN):
    os.environ['LD_LIBRARY_PATH'] = LIBS + ((':' + os.environ['LD_LIBRARY_PATH']) if os.environ.get('LD_LIBRARY_PATH') else '')
    LAUNCH['executable_path'] = BIN


def log(name, ok, detail=''):
    report.append((name, ok, detail))
    print(('PASS ' if ok else 'FAIL ') + name + ((' :: ' + str(detail)) if detail else ''))


MEASURE = """() => {
  const box = document.querySelector('#affBox');
  const strip = box.querySelector('.aff-tiles');
  const tiles = [...strip.querySelectorAll('.aff-tile')];
  const br = box.getBoundingClientRect();
  const rows = {};
  const info = tiles.map(t => {
    const r = t.getBoundingClientRect();
    if (r.top !== undefined) (rows[Math.round(r.top)] = rows[Math.round(r.top)] || []).push(Math.round(r.left));
    return { label: t.textContent.trim(), href: t.getAttribute('href'), l: Math.round(r.left), r: Math.round(r.right), t: Math.round(r.top), b: Math.round(r.bottom), w: Math.round(r.width), h: Math.round(r.height), clipped: t.scrollWidth > t.clientWidth + 1 };
  });
  const stripR = strip.getBoundingClientRect();
  return {
    count: tiles.length,
    rows: Object.keys(rows).length,
    perRow: Object.values(rows).map(v => v.length),
    tiles: info,
    overflowX: document.documentElement.scrollWidth - window.innerWidth,
    stripClipped: strip.scrollWidth > strip.clientWidth + 1,
    insideBox: info.every(i => i.l >= Math.round(br.left) - 1 && i.r <= Math.round(br.right) + 1),
    stripW: Math.round(stripR.width)
  };
}"""

with sync_playwright() as pw:
    browser = pw.chromium.launch(**LAUNCH, args=['--autoplay-policy=no-user-gesture-required', '--mute-audio'])

    # ── 폰 폭 390 / 375 / 360 / 320 ──
    for w, h in [(390, 844), (375, 812), (360, 800), (320, 700)]:
        page = browser.new_page(viewport={'width': w, 'height': h})
        errors = []
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.on('console', lambda m: errors.append('console:' + m.text) if m.type == 'error' else None)
        page.goto(URL)
        page.wait_for_timeout(800)
        m = page.evaluate(MEASURE)
        log(f'[{w}px] 콘솔·페이지 에러 0', len(errors) == 0, errors[:3])
        log(f'[{w}px] 칩 4개', m['count'] == 4, m['count'])
        log(f'[{w}px] 두 줄(2×2)', m['rows'] == 2 and m['perRow'] == [2, 2], m['perRow'])
        log(f'[{w}px] 페이지 가로 스크롤 0', m['overflowX'] <= 0, m['overflowX'])
        log(f'[{w}px] 띠 안에서 잘리지 않음', m['insideBox'] and not m['stripClipped'], m['stripW'])
        log(f'[{w}px] 칩 글자 잘림 없음', all(not t['clipped'] for t in m['tiles']),
            [t['label'] for t in m['tiles'] if t['clipped']])
        shot = os.path.join(OUT, f'aff_{w}.png')
        page.locator('#affBox').screenshot(path=shot)
        page.screenshot(path=os.path.join(OUT, f'page_{w}.png'))
        print('  shot', shot)
        page.close()

    # ── 데스크톱 768 ──
    page = browser.new_page(viewport={'width': 768, 'height': 900})
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.on('console', lambda m: errors.append('console:' + m.text) if m.type == 'error' else None)
    page.goto(URL)
    page.wait_for_timeout(800)
    m = page.evaluate(MEASURE)
    log('[768px] 콘솔 에러 0', len(errors) == 0, errors[:3])
    log('[768px] 4칩 한 줄', m['rows'] == 1 and m['perRow'] == [4], m['perRow'])
    page.locator('#affBox').screenshot(path=os.path.join(OUT, 'aff_768.png'))
    page.close()

    # ── 링크 값 · index.html ──
    page = browser.new_page(viewport={'width': 390, 'height': 844})
    page.goto(URL)
    page.wait_for_timeout(500)
    hrefs = page.evaluate("() => [...document.querySelectorAll('.aff-tile')].map(a => a.getAttribute('href'))")
    log('[링크] 아고다 = 링크프라이스 지면 코드 A100710839',
        any(h == 'https://click.linkprice.com/click.php?m=agoda&a=A100710839&l=0000' for h in hrefs), hrefs)
    log('[링크] 기존 3칩 유지',
        'https://link.coupang.com/a/i5P7IOoDNk' in hrefs and 'https://cshop.naver.com/geakul_shop' not in hrefs
        and 'https://cshop.naver.com/gaekkul_shop' in hrefs and 'https://s.click.aliexpress.com/e/_c4UG8Nfr' in hrefs, hrefs)
    page.close()

    page = browser.new_page(viewport={'width': 390, 'height': 844})
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.on('console', lambda m: errors.append('console:' + m.text) if m.type == 'error' else None)
    page.goto(INDEX_URL)
    page.wait_for_timeout(1200)
    log('[index] 콘솔·페이지 에러 0', len(errors) == 0, errors[:3])
    ver = page.evaluate("() => document.title")
    log('[index] title v3.9.23', 'v3.9.23' in ver, ver)
    page.screenshot(path=os.path.join(OUT, 'index_top.png'))
    page.close()
    browser.close()

fail_n = sum(0 if ok else 1 for _, ok, _ in report)
with open(os.path.join(OUT, 'report.json'), 'w', encoding='utf-8') as f:
    json.dump([{'check': n, 'ok': ok, 'detail': str(d)} for n, ok, d in report], f, ensure_ascii=False, indent=1)
print(f'-- {len(report) - fail_n} PASS / {fail_n} FAIL → {OUT}')
sys.exit(0 if fail_n == 0 else 1)
