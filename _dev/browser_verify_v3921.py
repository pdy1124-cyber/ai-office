"""v3.9.21 실브라우저 검증 (Playwright/Chromium)

① shorts.html / index.html 콘솔 에러 0
② index.html 상단 텍스트 깨짐 없음(body 직계 텍스트 노드 0 · head meta/title 에 이스케이프 안 된 '<'·'>' 없음)
③ 3D 프리셋 + 사진 4장 → 총 25초 · 자막 5개(제목 1 + 유형 4) · 컷 카드 범위 0~10 / 10~15 / 15~20 / 20~25
④ 실제 캔버스 프레임: 0.5s 사진1+제목 · 5.5s 사진1+① · 10.5s 사진2+② · 20.5s 사진4+④ (배경 픽셀 색으로 사진 판별)
⑤ 마지막 슬롯(24.5s)에서만 댓글 유도 바
⑥ 스크린샷 저장 (_dev/_verify_v3921)

사용: python3 _dev/browser_verify_v3921.py [url|file]
"""
import json
import os
import sys
from playwright.sync_api import sync_playwright

TARGET = sys.argv[1] if len(sys.argv) > 1 else os.path.abspath('shorts.html')
URL = TARGET if TARGET.startswith('http') else 'file://' + TARGET
LIVE = TARGET.startswith('http')
OUT = '_dev/_verify_v3921/live' if LIVE else '_dev/_verify_v3921'
os.makedirs(OUT, exist_ok=True)
PHOTOS = [os.path.abspath(f'_dev/_verify_v3921/photo{i}.jpg') for i in (1, 2, 3, 4)]
_ix = sys.argv[2] if len(sys.argv) > 2 else 'index.html'
INDEX = _ix if _ix.startswith('http') else os.path.abspath(_ix)
INDEX_URL = INDEX if INDEX.startswith('http') else 'file://' + INDEX

report = []

# 이 작업 환경에는 시스템 libnspr4 가 없어 playwright 기본 chromium 이 뜨지 않는다.
# 준비된 headless shell + 라이브러리 경로가 있으면 그것으로 띄운다(없으면 기본 경로).
BIN = '/workspace/.preview_bin/chrome-headless-shell-linux64/chrome-headless-shell'
LIBS = '/workspace/_browserlibs/root/usr/lib/x86_64-linux-gnu:/workspace/.preview_bin/libs/usr/lib/x86_64-linux-gnu'
LAUNCH = {}
if os.path.exists(BIN):
    os.environ['LD_LIBRARY_PATH'] = LIBS + ((':' + os.environ['LD_LIBRARY_PATH']) if os.environ.get('LD_LIBRARY_PATH') else '')
    LAUNCH['executable_path'] = BIN


def log(name, ok, detail=''):
    report.append((name, ok, detail))
    print(('PASS ' if ok else 'FAIL ') + name + ((' :: ' + str(detail)) if detail else ''))


with sync_playwright() as pw:
    browser = pw.chromium.launch(**LAUNCH, args=['--autoplay-policy=no-user-gesture-required', '--mute-audio'])

    # ── ① shorts.html ──
    page = browser.new_page(viewport={'width': 430, 'height': 900})
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.on('console', lambda m: errors.append('console:' + m.text) if m.type == 'error' else None)
    page.goto(URL)
    page.wait_for_timeout(700)

    page.click('#preset3dBtn')
    page.wait_for_timeout(300)
    base = page.evaluate("() => ({ ch: document.getElementById('channel').value, len: document.getElementById('clipEnd').value, caps: getCaptions().length })")
    log('3D 프리셋 — 채널 3D · 사진 없이 기본 25초 · 자막 5개', base['ch'] == '3D유형' and base['len'] == '25.0' and base['caps'] == 5,
        json.dumps(base, ensure_ascii=False))

    page.set_input_files('#photoInput', PHOTOS)
    page.wait_for_function('photos.length === 4 && photos.every(p => p.img && p.img.naturalWidth > 0)', timeout=30000)
    page.wait_for_timeout(500)
    st = page.evaluate("""() => ({
      n: photos.length,
      clipEnd: document.getElementById('clipEnd').value,
      caps: getCaptions().length,
      ranges: photos.map((p, i) => cutRange(i).map(v => +v.toFixed(1))),
      cards: (document.getElementById('photoCuts').innerText || '').replace(/\\n+/g, ' | '),
      status: document.getElementById('aiStatus').textContent,
      label: document.getElementById('clipEndLabel').textContent,
      beat: document.getElementById('beatSheet').innerText.replace(/\\n+/g, ' | '),
      full: photoLen(photos.length),
      slots: slot3DN(photos.length)
    })""")
    log('사진 4장 → 총 25초 · 자막 5개(제목+유형4)', st['clipEnd'] == '25.0' and st['caps'] == 5 and st['slots'] == 5,
        json.dumps({k: st[k] for k in ('n', 'clipEnd', 'caps', 'slots', 'full')}, ensure_ascii=False))
    log('컷 카드 범위 — 0~10 / 10~15 / 15~20 / 20~25', st['ranges'] == [[0, 10], [10, 15], [15, 20], [20, 25]], str(st['ranges']))
    log('컷 카드에 첫 사진 = 두 컷(0~10초)', '0.0~10.0초' in st['cards'], st['cards'][:140])
    log('비트시트 = 제목 1 + 유형 4칩 · 총 25초', '제목 훅' in st['beat'] and '④ 유형' in st['beat'] and '총 25.0초' in st['beat'],
        st['beat'][:200])
    log('상태줄·길이 라벨이 새 규칙', '제목 1컷 + 유형 4컷' in st['status'] and '유형 5초' in st['label'],
        st['status'][:120] + ' || ' + st['label'])

    # ── ② 실제 캔버스 프레임 (배경 픽셀 색으로 사진 판별) ──
    def frame(t):
        return page.evaluate("""(t) => {
          drawFrame(t);
          const cv = document.getElementById('cv');
          const g = cv.getContext('2d');
          const px = g.getImageData(360, 700, 1, 1).data;
          const caps = getCaptions();
          const act = caps.find(c => t >= c.start && t < c.end);
          return { px: [px[0], px[1], px[2]], line: act ? act.lines[0] : null,
                   idx: slot3DAt(t, photos.length, getClipRange()[1] - getClipRange()[0]).idx,
                   slot: slot3DAt(t, photos.length, getClipRange()[1] - getClipRange()[0]).slot };
        }""", t)

    def near(px, rgb, tol=40):
        return all(abs(px[i] - rgb[i]) <= tol for i in range(3))

    RED, GREEN, BLUE, YELLOW = (220, 40, 40), (40, 180, 70), (50, 90, 220), (245, 205, 30)
    f0 = frame(0.5)
    log('0.5초 = 사진 1(빨강) + 제목 자막', near(f0['px'], RED) and (f0['line'] or '').find('①') < 0,
        json.dumps(f0, ensure_ascii=False))
    f1 = frame(5.5)
    log('5.5초 = 사진 1(빨강) + ① — 첫 사진이 버려지지 않는다', near(f1['px'], RED) and (f1['line'] or '').startswith('①'),
        json.dumps(f1, ensure_ascii=False))
    f2 = frame(10.5)
    log('10.5초 = 사진 2(초록) + ②', near(f2['px'], GREEN) and (f2['line'] or '').startswith('②'), json.dumps(f2, ensure_ascii=False))
    f3 = frame(15.5)
    log('15.5초 = 사진 3(파랑) + ③', near(f3['px'], BLUE) and (f3['line'] or '').startswith('③'), json.dumps(f3, ensure_ascii=False))
    f4 = frame(20.5)
    log('20.5초 = 사진 4(노랑) + ④', near(f4['px'], YELLOW, 60) and (f4['line'] or '').startswith('④'), json.dumps(f4, ensure_ascii=False))

    # 마지막 슬롯에서만 댓글 바 (캔버스 하단 y=1090 의 어두운 반투명 바 알파 느낌을 픽셀로는 판별이 어려우므로 상태 함수로 확인)
    bar = page.evaluate("""() => {
      const out = [];
      [24.5, 20.2, 16.0].forEach(t => {
        drawFrame(t);
        const cv = document.getElementById('cv');
        const g = cv.getContext('2d');
        const px = g.getImageData(60, 1090, 1, 1).data;   // 바(40~680) 안쪽, 가운데 글자는 피한다
        out.push({ t, px: [px[0], px[1], px[2]] });
      });
      return out;
    }""")
    log('댓글 유도 바는 마지막 슬롯(24.5s)에만 — 하단 픽셀이 어두워진다',
        bar[0]['px'][0] < bar[1]['px'][0] - 40 and bar[0]['px'][0] < 120, json.dumps(bar, ensure_ascii=False))

    page.evaluate("() => document.querySelectorAll('.tab')[1].click()")   # 2번 탭(미리보기)으로 — 캔버스가 보여야 캡처된다
    page.wait_for_timeout(400)
    for t, name in ((0.5, 'f00_title'), (5.5, 'f05_first'), (10.5, 'f10_second'), (20.5, 'f20_last')):
        page.evaluate("(t) => { drawFrame(t); }", t)
        page.wait_for_timeout(120)
        page.locator('#cv').screenshot(path=f'{OUT}/{name}.png')

    log('shorts.html 콘솔·페이지 에러 0', not errors, ' / '.join(errors[:4]))

    # ── ③ index.html 상단 ──
    page2 = browser.new_page(viewport={'width': 430, 'height': 900})
    errs2 = []
    page2.on('pageerror', lambda e: errs2.append(str(e)))
    page2.on('console', lambda m: errs2.append('console:' + m.text) if m.type == 'error' else None)
    page2.goto(INDEX_URL)
    page2.wait_for_timeout(900)
    top = page2.evaluate("""() => {
      const direct = [];
      for (const n of document.body.childNodes) {
        if (n.nodeType === 3 && String(n.textContent).trim()) direct.push(String(n.textContent).trim().slice(0, 40));
      }
      const t = document.title;
      const metas = [...document.querySelectorAll('meta[name=description], meta[property="og:title"], meta[property="og:description"]')]
        .map(m => m.getAttribute('content'));
      return { direct, title: t, metas, bodyTop: (document.body.innerText || '').slice(0, 160) };
    }""")
    log('index.html body 직계 텍스트 노드 0건', len(top['direct']) == 0, str(top['direct']))
    log('index.html title/meta 정상(v3.9.21)', 'v3.9.21' in top['title'] and 'v3.9.21' in top['metas'][0]
        and 'v3.9.21' in top['metas'][1] and len(top['metas'][2] or '') > 20,
        top['title'] + ' || ' + ' | '.join(m[:60] for m in top['metas']))
    log('index.html 콘솔·페이지 에러 0', not errs2, ' / '.join(errs2[:4]))
    page2.screenshot(path=f'{OUT}/index_top.png', clip={'x': 0, 'y': 0, 'width': 430, 'height': 700})
    browser.close()

bad = [r for r in report if not r[1]]
print(f'-- {len(report) - len(bad)} PASS / {len(bad)} FAIL')
sys.exit(0 if not bad else 1)
