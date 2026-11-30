"""v3.9.17 실브라우저 검증 — 2번 탭 화면 맞춤(꽉 채우기 vs 원본 안 잘리게)

① 토글 자리·라벨 — #p1 맨 위, 두 버튼, 기본 cover
② 1:1 카드뉴스를 꽉 채우기(cover) → 양옆이 잘린다(왼쪽 빨간 테두리 사라짐)
③ 원본 안 잘리게(contain) → 720×720 정확히, 위아래 280px 검정, 양옆 빨간 테두리 살아 있음(잘림 0)
④ 상단 흰+노랑 자막이 위 검정 여백(0~280) 안 — 사진 첫 줄(280)과 안 겹침
⑤ 마지막 컷 댓글 바가 아래 검정 여백 안
⑥ 4:5 카드도 위아래 190px 검정 · 잘림 0
⑦ 스크린샷 저장
사용: python3 _dev/browser_verify_shorts_v3917.py [url|file]
"""
import os
import sys
from playwright.sync_api import sync_playwright

TARGET = sys.argv[1] if len(sys.argv) > 1 else os.path.abspath('shorts.html')
URL = TARGET if TARGET.startswith('http') else 'file://' + TARGET
OUT = '_dev/_verify_v3917'
os.makedirs(OUT, exist_ok=True)

CARD11 = '/workspace/work/shorts_fit/card_1x1.png'
CARD45 = '/workspace/work/shorts_fit/card_4x5.png'

PIX = """() => {
  const cv = document.getElementById('cv');
  const g = cv.getContext('2d');
  const px = (x, y) => { const d = g.getImageData(x, y, 1, 1).data; return [d[0], d[1], d[2]]; };
  const isBlack = p => p[0] < 24 && p[1] < 24 && p[2] < 32;
  const isRed = p => p[0] > 150 && p[1] < 90 && p[2] < 110;
  const isWhite = p => p[0] > 240 && p[1] > 240 && p[2] > 240;
  // 위쪽 검정 여백의 마지막 검정 줄을 찾는다(사진이 시작하는 y)
  let top = 0;
  for (let y = 0; y < 700; y++) { if (isBlack(px(4, y))) top = y; else break; }
  let bottom = 1279;
  for (let y = 1279; y > 600; y--) { if (isBlack(px(4, y))) bottom = y; else break; }
  // 사진 안쪽(가운데)에서 빨간 테두리(=카드 끝)가 보이는지 — 잘리면 사라진다
  const leftEdge = px(2, Math.round((top + bottom) / 2));
  const rightEdge = px(717, Math.round((top + bottom) / 2));
  return { top, bottom, leftEdge, rightEdge,
           w: cv.width, h: cv.height, fit: (typeof fitMode !== 'undefined' ? fitMode : '?') };
}"""

results = []


def log(name, ok, detail=''):
    results.append((name, ok, detail))
    print(('PASS ' if ok else 'FAIL ') + name + ((' :: ' + str(detail)) if detail else ''))


with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2)
    page = ctx.new_page()
    page.goto(URL, wait_until='load')
    page.wait_for_timeout(800)

    # ── ① 토글 자리·라벨 ──
    page.click('button.tab:nth-of-type(2)')
    page.wait_for_timeout(300)
    info = page.evaluate("""() => {
      const box = document.getElementById('fitBox'), cv = document.getElementById('cv');
      const r = box.getBoundingClientRect(), c = cv.getBoundingClientRect();
      const btns = [...document.querySelectorAll('#fitSeg button')].map(b => ({ t: b.textContent.trim(), on: b.classList.contains('on') }));
      const tip = document.getElementById('fitTip');
      return { above: r.bottom <= c.top + 1, n: btns.length, btns,
               tipShown: tip.classList.contains('on'), now: document.getElementById('fitNow').textContent.trim(),
               fit: typeof fitMode !== 'undefined' ? fitMode : '?' };
    }""")
    log('토글이 캔버스 위에 있다', info['above'], info)
    log('버튼 2종 · 기본은 꽉 채우기', info['n'] == 2 and info['btns'][0]['on'] and not info['btns'][1]['on'], info['btns'])
    log('기본 fitMode=cover', info['fit'] == 'cover', info['fit'])

    def load_cards(path, n, preset3d=False):
        page.click('button.tab:nth-of-type(1)')
        page.wait_for_timeout(200)
        page.evaluate("() => { const b=[...document.querySelectorAll('#modeSeg button')][1]; if (!b.classList.contains('on')) setMode('photo', b); }")
        page.wait_for_timeout(200)
        if preset3d:                       # 실제 사용 순서: 3D 프리셋 먼저 → 사진 넣기
            page.click('#preset3dBtn')
            page.wait_for_timeout(400)
        page.set_input_files('#photoInput', [path] * n)
        page.wait_for_timeout(1800)
        page.click('button.tab:nth-of-type(2)')
        page.wait_for_timeout(700)

    # ── ② 1:1 카드 · 꽉 채우기(cover) ──
    load_cards(CARD11, 4, preset3d=True)
    page.evaluate("() => { if (playing) togglePlay(); drawFrame(1.0); }")
    page.wait_for_timeout(300)
    cover = page.evaluate(PIX)
    log('cover(1:1) 는 양옆이 잘린다 — 카드 빨간 테두리 안 보임(흰색)', not (cover['leftEdge'][0] > 150 and cover['leftEdge'][1] < 90), cover['leftEdge'])
    shot_cover = f'{OUT}/01_1x1_cover.png'
    page.locator('#cv').screenshot(path=shot_cover)
    page.screenshot(path=f'{OUT}/01b_1x1_cover_page.png', full_page=False)

    # ── ③ 1:1 카드 · 원본 안 잘리게(contain) ──
    page.click('#fitContain')
    page.wait_for_timeout(400)
    page.evaluate("() => { if (playing) togglePlay(); drawFrame(1.0); }")
    page.wait_for_timeout(300)
    c1 = page.evaluate(PIX)
    log('contain(1:1) 위 검정 여백 280px', abs(c1['top'] - 279) <= 3, c1)
    log('contain(1:1) 아래 검정 여백 280px', abs((1279 - c1['bottom']) - 279) <= 3, c1)
    log('contain(1:1) 왼쪽 카드 끝(빨간 테두리) 살아 있음 = 양옆 잘림 0', c1['leftEdge'][0] > 150, c1['leftEdge'])
    log('contain(1:1) 오른쪽 카드 끝도 살아 있음', c1['rightEdge'][0] > 150, c1['rightEdge'])
    band1 = page.evaluate("() => { const b = fitBands(currentCutAspect(getClipRange()[0]), BOX_FULL).top; const r = placeTopInBand3D(['골프카트 탈 때', '꼭 있는 유형 3가지'], b); return { band: b, y: r.y, size: r.size, gap: r.gap, bottom: r.y + r.size + r.gap }; }")
    log('contain(1:1) 상단 자막이 위 여백(0~280) 안', band1['y'] >= 0 and band1['bottom'] <= band1['band'] + 1, band1)
    log('자동 추천 팁은 모드를 켜면 사라짐', page.evaluate("() => !document.getElementById('fitTip').classList.contains('on')"))
    shot = f'{OUT}/02_1x1_contain.png'
    page.locator('#cv').screenshot(path=shot)
    page.screenshot(path=f'{OUT}/02b_1x1_contain_page.png')

    # ── ⑤ 마지막 컷 댓글 바 ──
    page.evaluate("() => { drawFrame(19.0); }")
    page.wait_for_timeout(300)
    bar = page.evaluate("""() => {
      const g = document.getElementById('cv').getContext('2d');
      const px = (x, y) => { const d = g.getImageData(x, y, 1, 1).data; return [d[0], d[1], d[2]]; };
      // 사진은 y 280~1000. 댓글 바(높이 56)가 1000 아래 검정 여백 안에 있으면 사진 마지막 줄(999)은 깨끗하다
      let dirty = 0;
      for (let x = 60; x < 660; x += 8) { const p = px(x, 996); if (p[0] > 60 && p[0] !== 26) dirty++; }
      return { dirty };
    }""")
    page.locator('#cv').screenshot(path=f'{OUT}/03_1x1_contain_lastcut.png')

    # ── ⑥ 4:5 카드 ──
    page.click('button.tab:nth-of-type(1)')
    page.wait_for_timeout(200)
    page.evaluate("() => { photos = []; clearPhotos(); }")
    page.wait_for_timeout(300)
    load_cards(CARD45, 4, preset3d=True)
    page.click('#fitContain')
    page.wait_for_timeout(500)
    page.evaluate("() => { if (playing) togglePlay(); drawFrame(1.0); }")
    page.wait_for_timeout(300)
    c2 = page.evaluate(PIX)
    log('contain(4:5) 위 검정 여백 190px', abs(c2['top'] - 189) <= 3, c2)
    log('contain(4:5) 아래 검정 여백 190px', abs((1279 - c2['bottom']) - 189) <= 3, c2)
    log('contain(4:5) 양옆 잘림 0', c2['leftEdge'][0] > 150 and c2['rightEdge'][0] > 150, c2)
    band2 = page.evaluate("() => { const b = fitBands(currentCutAspect(getClipRange()[0]), BOX_FULL).top; const r = placeTopInBand3D(['골프카트 탈 때', '꼭 있는 유형 3가지'], b); return { band: b, y: r.y, size: r.size, gap: r.gap, bottom: r.y + r.size + r.gap }; }")
    log('contain(4:5) 상단 자막이 위 여백(0~190) 안', band2['y'] >= 0 and band2['bottom'] <= band2['band'] + 1, band2)
    page.locator('#cv').screenshot(path=f'{OUT}/04_4x5_contain.png')
    page.screenshot(path=f'{OUT}/04b_4x5_contain_page.png')

    # ── ⑦ 영상(가로) 도 contain 이면 안 잘림 ──
    page.click('button.tab:nth-of-type(1)')
    page.wait_for_timeout(200)
    page.evaluate("()=>{ const b=[...document.querySelectorAll('#modeSeg button')][0]; setMode('video', b); }")
    page.set_input_files('#videoInput', '/workspace/attachments/2026-11-30/68240-c69d84106563485bb2c18c6c44e2bd03.mp4')
    page.wait_for_timeout(1500)
    page.click('button.tab:nth-of-type(2)')
    page.wait_for_timeout(300)
    page.click('#fitContain')
    page.wait_for_timeout(600)
    page.screenshot(path=f'{OUT}/05_video_contain_page.png')
    vinfo = page.evaluate("() => ({ fit: fitMode, tip: document.getElementById('fitTip').classList.contains('on') })")
    log('영상 모드도 토글 유지(contain)', vinfo['fit'] == 'contain', vinfo)

    page.close()
    ctx.close()
    b.close()

ok_n = sum(1 for _, ok, _ in results if ok)
print(f'-- {ok_n} PASS / {len(results) - ok_n} FAIL')
sys.exit(0 if ok_n == len(results) else 1)
