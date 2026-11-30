"""v3.9.16 실브라우저 검증 — STEP 1(AI 분석 버튼) ~ 슬림 광고 띠 ~ STEP 2 상단이 한 화면에 들어오는지
① 순서: AI 분석 버튼 < 광고 띠(#affBox) < STEP 2(#photoFlowArea)
② 높이: 광고 띠 전체 높이(모바일 390px / 데스크톱 1200px) · 배너 ≤78px · 특가 칩 1줄
③ 링크·배너 ID·대가성 문구 보존
④ STEP 1 버튼 ~ STEP 2 상단 거리 < 모바일 화면 높이(844)
사용: python3 _dev/browser_verify_shorts_v3916.py [url|file]
"""
import os
import sys
from playwright.sync_api import sync_playwright

TARGET = sys.argv[1] if len(sys.argv) > 1 else os.path.abspath('shorts.html')
URL = TARGET if TARGET.startswith('http') else 'file://' + TARGET
OUT = '_dev/_verify_v3916'
os.makedirs(OUT, exist_ok=True)

results = []


def log(name, ok, detail=''):
    results.append((name, ok, detail))
    print(('PASS ' if ok else 'FAIL ') + name + ((' :: ' + str(detail)) if detail else ''))


MEASURE = """() => {
  const r = el => { if (!el) return null; const b = el.getBoundingClientRect();
    return {top: Math.round(b.top), bottom: Math.round(b.bottom), h: Math.round(b.height), w: Math.round(b.width)}; };
  const q = s => document.querySelector(s);
  const box = document.getElementById('affBox');
  const tiles = q('.aff-tiles');
  const dynBox = document.getElementById('affDyn');
  const mw = q('.dyn-m-wrap');
  const pc = q('.dyn-pc');
  const fb = q('.dyn-fb');
  const vis = el => el && el.offsetParent !== null;
  return {
    aiBtn: r(document.getElementById('aiBtn')),
    aff: r(box),
    step2: r(document.getElementById('photoFlowArea')),
    head: r(q('.aff-head')),
    dyn: r(dynBox),
    dynM: r(document.getElementById('dynM')),
    dynP: r(document.getElementById('dynP')),
    mw: r(mw), pc: r(pc),
    mwVis: vis(mw), pcVis: vis(pc && pc.querySelector('iframe')) || (pc && getComputedStyle(pc).display !== 'none'),
    fbVis: vis(fb),
    tiles: r(tiles),
    tilesScroll: tiles ? tiles.scrollWidth - tiles.clientWidth : -1,
    tileH: tiles && tiles.firstElementChild ? r(tiles.firstElementChild).h : -1,
    tileCount: tiles ? tiles.querySelectorAll('.aff-tile').length : 0,
    note: r(q('.aff-note')),
    vh: window.innerHeight,
    vw: window.innerWidth,
    docScroll: document.documentElement.scrollWidth > document.documentElement.clientWidth,
  };
}"""

with sync_playwright() as p:
    b = p.chromium.launch()
    for label, vp in [('mobile', {'width': 390, 'height': 844}), ('desktop', {'width': 1200, 'height': 900})]:
        ctx = b.new_context(viewport=vp, device_scale_factor=2 if label == 'mobile' else 1,
                            is_mobile=(label == 'mobile'), has_touch=(label == 'mobile'))
        pg = ctx.new_page()
        errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(URL, wait_until='load')
        pg.wait_for_timeout(600)
        # 사진 모드 + STEP 2 를 실제 화면처럼 열어 놓고(레이아웃 측정) 광고 띠 자리를 본다
        pg.evaluate("""() => {
          const seg = document.querySelectorAll('#modeSeg button');
          if (seg[1]) seg[1].click();
          const f = document.getElementById('photoFlowArea');
          f.style.display = 'block';
          if (window.fitDyn) window.fitDyn();
        }""")
        pg.wait_for_timeout(1500)        # 쿠팡 위젯 로드/폴백 판정 대기
        m = pg.evaluate(MEASURE)
        print('\n===', label, m['vw'], 'x', m['vw'] and m['vh'])
        print({k: m[k] for k in ('aiBtn', 'aff', 'step2', 'head', 'dyn', 'mw', 'pc', 'tiles', 'note')})
        print('mwVis', m['mwVis'], 'pcVis', m['pcVis'], 'fbVis', m['fbVis'], 'tilesScroll', m['tilesScroll'], 'tileH', m['tileH'])
        gap = m['step2']['top'] - m['aiBtn']['top'] if m['step2'] else -1
        log(f'[{label}] 순서 — AI 버튼 < 광고 < STEP 2',
            m['aiBtn']['bottom'] <= m['aff']['top'] + 1 and m['aff']['bottom'] <= m['step2']['top'] + 1,
            f"ai {m['aiBtn']['bottom']} / aff {m['aff']['top']}~{m['aff']['bottom']} / step2 {m['step2']['top']}")
        banner_h = max([x['h'] for x in (m['mwVis'] and m['mw'] or None, m['pcVis'] and m['pc'] or None, m['fbVis'] and m['dyn'] or None) if x] or [0])
        log(f'[{label}] 배너 높이 ≤ 78px', 0 < banner_h <= 78, banner_h)
        log(f'[{label}] 광고 띠 전체 높이 슬림(≤190px)', m['aff']['h'] <= 190, m['aff']['h'])
        log(f'[{label}] 특가 5개가 1줄 칩(높이 ≤40px)', m['tileCount'] == 5 and m['tileH'] <= 40, f"n={m['tileCount']} h={m['tileH']}")
        log(f'[{label}] 대가성 문구 보임', bool(m['note']) and m['note']['h'] > 0, m['note']['h'] if m['note'] else 0)
        log(f'[{label}] 가로 스크롤 없음(페이지)', not m['docScroll'])
        if label == 'mobile':
            log('[mobile] STEP 1 버튼 ~ STEP 2 상단이 한 화면(844)', gap <= m['vh'], f'gap={gap} / vh={m["vh"]}')

        # 링크·ID 보존 확인
        links = pg.eval_on_selector_all('.aff-tile', "els => els.map(e => e.getAttribute('href'))")
        ids = pg.eval_on_selector_all('#affDyn iframe', "els => els.map(e => (e.getAttribute('src') || '').match(/id=(\\d+)/)[1])")
        note = pg.eval_on_selector('.aff-note', 'e => e.textContent')
        log(f'[{label}] 특가 링크 5종 보존', links == ['https://link.coupang.com/a/i5P7IOoDNk',
                                              'https://s.click.aliexpress.com/e/_c4UG8Nfr',
                                              'https://s.click.aliexpress.com/e/_c4tN1lfn',
                                              'https://s.click.aliexpress.com/e/_c2wfApfX',
                                              'https://cshop.naver.com/gaekkul_shop'], links)
        log(f'[{label}] 쿠팡 배너 ID 보존', sorted(ids) == ['1060863', '1060865'], ids)
        log(f'[{label}] 대가성 문구 원문 보존',
            '쿠팡 파트너스 활동의 일환으로' in note and '알리익스프레스·네이버 쇼핑커넥트' in note, note[:40])

        # 스크린샷: STEP 1 버튼 ~ 광고 띠 ~ STEP 2 상단
        top = max(0, m['aiBtn']['top'] - 18)
        bottom = min(m['step2']['top'] + 120, m['vh'])
        pg.screenshot(path=f'{OUT}/{label}_step1_ad_step2.png')
        pg.screenshot(path=f'{OUT}/{label}_step1_ad_step2_crop.png',
                      clip={'x': 0, 'y': top, 'width': m['vw'], 'height': min(bottom, 900) - top})
        pg.evaluate("document.getElementById('affBox').scrollIntoView({block:'center'})")
        pg.wait_for_timeout(300)
        pg.screenshot(path=f'{OUT}/{label}_aff_center.png')
        log(f'[{label}] 콘솔 에러 0건', not errs, errs[:2])
        ctx.close()
    b.close()

fail = [n for n, ok, _ in results if not ok]
print(f'\n-- {len(results) - len(fail)} PASS / {len(fail)} FAIL')
sys.exit(1 if fail else 0)
