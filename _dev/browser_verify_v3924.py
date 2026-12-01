"""v3.9.24 실브라우저 검증 (Playwright/Chromium) — 390px 모바일 · 1280px 데스크톱

① 헤더 ⚙️ API 키 옆 📖 사용법 → #guideModal 열림/스크롤/닫힘
② ✍️ 직접 멘트 — 사진 4장 + textarea 한 번에("제목 2줄 + 1. 2. 3. 4.") → hook1·hook2·컷 자막 4개
   → 컷 카드 자막 1줄 → [2. 미리보기·저장] 탭 전환
③ 2번 탭 맨 위 #affBox2 광고 띠가 화면 안에 보이고, 배너 iframe ID·특가 4칩(아고다 A100710839)·대가성 문구 확인
④ 1번 탭 #affBox 가 STEP 1(AI 버튼)과 STEP 2 사이에 그대로
⑤ 3D 프리셋 = 칩(작음) vs ✨ AI = 메인 큰 버튼 — 크기 비교
⑥ 가로 스크롤 없음 · JS 에러 0건 · 화면 캡처

사용: TMPDIR=/workspace/.tmp PLAYWRIGHT_BROWSERS_PATH=/workspace/.cache/ms-playwright \
      python3 _dev/browser_verify_v3924.py [url|file]
"""
import os
import sys
import json
from PIL import Image
from playwright.sync_api import sync_playwright

TARGET = sys.argv[1] if len(sys.argv) > 1 else os.path.abspath('shorts.html')
URL = TARGET if TARGET.startswith('http') else 'file://' + TARGET
OUT = '_dev/_verify_v3924'
os.makedirs(OUT, exist_ok=True)

# 테스트용 사진 4장 (실제 파일 업로드 경로로 넣는다)
imgs = []
for i, color in enumerate([(70, 120, 200), (200, 120, 70), (90, 170, 110), (180, 90, 160)]):
    p = os.path.join(OUT, f'photo_{i + 1}.png')
    im = Image.new('RGB', (600, 800), color)
    im.save(p)
    imgs.append(os.path.abspath(p))

report = []


def log(name, ok, detail=''):
    report.append((name, ok, detail))
    print(('PASS ' if ok else 'FAIL ') + name + ((' :: ' + str(detail)) if (detail != '' and not ok) else ''))


MANUAL = ("골프카트 탈 때\n꼭 있는 유형 4가지 🚩\n"
          "1. 출발만 하려 하면 짐 챙기는 타입 🎒\n"
          "2. 타자마자 인간 내비게이션 되는 타입 👉\n"
          "3. 방금 샷 망하고 계속 조용해지는 타입 😶\n"
          "4. 뒷자리에서 잠드는 타입 💤")


def run(pw, label, width, height):
    print(f'\n===== {label} {width}×{height} =====')
    browser = pw.chromium.launch()
    page = browser.new_page(viewport={'width': width, 'height': height}, device_scale_factor=1)
    errors = []
    page.on('pageerror', lambda e: errors.append('pageerror: ' + str(e)))

    def on_console(m):
        if m.type != 'error':
            return
        t = m.text
        # 광고 iframe(쿠팡·링크프라이스) 네트워크 차단은 페이지 JS 에러가 아니다
        if 'ads-partners' in t or 'coupang' in t or 'net::' in t or 'Failed to load resource' in t:
            return
        errors.append('console.error: ' + t)
    page.on('console', on_console)
    page.goto(URL, wait_until='load')
    page.wait_for_timeout(600)

    # ── ① 헤더 + 사용법 모달 ──
    kv = page.locator('#keyBadge').bounding_box()
    gb = page.locator('#guideBtn').bounding_box()
    log(f'[{label}] 헤더 ⚙️ API 키 옆 📖 사용법', bool(kv and gb) and gb['x'] > kv['x'] - 1 and abs(gb['y'] - kv['y']) < 6)
    page.click('#guideBtn')
    page.wait_for_timeout(300)
    modal_open = page.evaluate("document.getElementById('guideModal').classList.contains('open')")
    body_len = page.evaluate("document.getElementById('guideBody').innerText.length")
    body_scroll = page.evaluate("(function(){var b=document.getElementById('guideBody');return b.scrollHeight > b.clientHeight;})()")
    log(f'[{label}] 📖 사용법 모달 열림 · 본문 김', modal_open and body_len > 2000, (modal_open, body_len))
    log(f'[{label}] 모달 본문 스크롤 가능', bool(body_scroll))
    page.screenshot(path=f'{OUT}/{label}_guide_modal.png')
    page.click('#guideModal .x-btn')
    page.wait_for_timeout(200)
    log(f'[{label}] 모달 닫힘', not page.evaluate("document.getElementById('guideModal').classList.contains('open')"))

    # ── ⑤ 3D 칩 vs AI 버튼 크기 ──
    chip = page.locator('#preset3dBtn').bounding_box()
    aib = page.locator('#aiBtn').bounding_box()
    log(f'[{label}] 3D 프리셋은 작은 칩(높이 {round(chip["height"])}px) · AI 버튼(높이 {round(aib["height"])}px)이 메인',
        chip['height'] < aib['height'] * 0.75 and chip['y'] < aib['y'])
    chip_bg = page.evaluate("getComputedStyle(document.getElementById('preset3dBtn')).backgroundColor")
    log(f'[{label}] 3D 칩은 파란 실행 버튼이 아님({chip_bg})', chip_bg not in ('rgb(37, 99, 235)', 'rgb(29, 78, 216)'))

    # ── ② 직접 멘트 ──
    page.click('#modeSeg button:nth-child(2)')          # 🖼️ 사진 여러 장
    page.wait_for_timeout(200)
    page.set_input_files('#photoInput', imgs)
    page.wait_for_timeout(900)
    n_photos = page.evaluate('photos.length')
    log(f'[{label}] 사진 4장 업로드', n_photos == 4, n_photos)
    page.fill('#manualTa', MANUAL)
    page.click('#manualApplyBtn')
    page.wait_for_timeout(400)
    st = page.evaluate("""() => ({
      hook1: document.getElementById('hook1').value,
      hook2: document.getElementById('hook2').value,
      caps: JSON.parse(document.getElementById('captionsJson').value || '[]'),
      clipEnd: document.getElementById('clipEnd').value,
      result: document.getElementById('manualResult').textContent,
      ccap: document.querySelectorAll('#photoCuts .ccap').length,
      ccapTxt: (document.querySelector('#photoCuts .ccap') || {}).textContent || '',
      cuts: document.querySelectorAll('#photoCuts .cut').length
    })""")
    log(f'[{label}] 적용 → 훅 1줄', st['hook1'] == '골프카트 탈 때', st['hook1'])
    log(f'[{label}] 적용 → 훅 2줄', st['hook2'] == '꼭 있는 유형 4가지 🚩', st['hook2'])
    log(f'[{label}] 적용 → 컷 자막 4개', len(st['caps']) == 4 and st['caps'][0]['lines'][0].startswith('출발만'), st['caps'])
    log(f'[{label}] 총 길이 20초', st['clipEnd'] == '20.0', st['clipEnd'])
    log(f'[{label}] 컷 카드 4개 · 자막 1줄 표시', st['cuts'] == 4 and st['ccap'] == 4 and '자막 · ' in st['ccapTxt'], (st['cuts'], st['ccap'], st['ccapTxt']))
    page.screenshot(path=f'{OUT}/{label}_manual_applied.png', full_page=False)

    # ── STEP 2 로 이동 → 바로 위 광고 띠가 시야에 걸치는지 ──
    page.click('#manualStep2Btn')
    page.wait_for_timeout(2600)
    jump = page.evaluate("""() => {
      const a = document.getElementById('affBox').getBoundingClientRect();
      const f = document.getElementById('photoFlowArea').getBoundingClientRect();
      const hd = document.querySelector('header').getBoundingClientRect().height;
      return { adTop: a.top, adBottom: a.bottom, flowTop: f.top, h: a.height, hh: hd };
    }""")
    log(f'[{label}] STEP 2 이동 시 광고 띠 아래쪽이 헤더 밑에 보임(adBottom {round(jump["adBottom"])}px · 헤더 {round(jump["hh"])}px)',
        jump['hh'] + 10 < jump['adBottom'] <= jump['hh'] + 130 and jump['flowTop'] > jump['adBottom'], jump)

    # ── ④ 1번 탭 광고 자리 ──
    ad = page.evaluate("""() => {
      const a = document.getElementById('affBox');
      const ai = document.getElementById('aiBtn').getBoundingClientRect().top + window.scrollY;
      const fl = document.getElementById('photoFlowArea').getBoundingClientRect().top + window.scrollY;
      const at = a.getBoundingClientRect().top + window.scrollY;
      return { ai: ai, ad: at, flow: fl, dynM: (document.getElementById('dynM') || {}).src || '',
               dynP: (document.getElementById('dynP') || {}).src || '',
               tiles: Array.from(document.querySelectorAll('#affBox .aff-tile')).map(x => x.getAttribute('href')),
               note: document.querySelector('#affBox .aff-note').textContent };
    }""")
    log(f'[{label}] 1번 탭 광고 = AI 버튼과 STEP 2 사이', ad['ai'] < ad['ad'] < ad['flow'])
    log(f'[{label}] 1번 탭 배너 ID 1060865/1060863',
        'id=1060865' in ad['dynM'] and 'id=1060863' in ad['dynP'], (ad['dynM'][:60], ad['dynP'][:60]))
    log(f'[{label}] 1번 탭 특가 4칩 · 아고다 A100710839',
        len(ad['tiles']) == 4 and any('A100710839' in (t or '') for t in ad['tiles']), ad['tiles'])
    log(f'[{label}] 1번 탭 대가성 문구', '쿠팡 파트너스 활동의 일환으로' in ad['note'])

    # ── ③ 2번 탭 전환 → 맨 위 광고 띠가 화면 안 ──
    page.click('.tab:nth-child(2)')
    page.wait_for_timeout(900)
    p1 = page.evaluate("""() => {
      const b = document.getElementById('affBox2').getBoundingClientRect();
      const dyn = document.getElementById('affDyn2').getBoundingClientRect();
      return { open: document.getElementById('p1').classList.contains('on'), top: b.top, bottom: b.bottom,
               h: b.height, vh: window.innerHeight, dynH: dyn.height,
               tiles: document.querySelectorAll('#affBox2 .aff-tile').length,
               hrefs: Array.from(document.querySelectorAll('#affBox2 .aff-tile')).map(x => x.getAttribute('href')),
               scrollY: window.scrollY,
               canvas: !!document.getElementById('cv').getBoundingClientRect().height };
    }""")
    log(f'[{label}] 2번 탭 전환', p1['open'])
    log(f'[{label}] 2번 탭 광고 띠가 화면 안에 보임(top {round(p1["top"])} < 화면 {p1["vh"]})',
        p1['top'] >= 0 and p1['top'] < p1['vh'] * 0.5, p1)
    log(f'[{label}] 2번 탭 특가 4칩 · 아고다 A100710839',
        p1['tiles'] == 4 and any('A100710839' in (h or '') for h in p1['hrefs']), p1['hrefs'])
    page.screenshot(path=f'{OUT}/{label}_tab2_ad.png')

    # ── ⑥ 가로 스크롤 없음 ──
    ov = page.evaluate("({sw: document.documentElement.scrollWidth, iw: window.innerWidth})")
    log(f'[{label}] 가로 스크롤 없음({ov["sw"]} <= {ov["iw"]})', ov['sw'] <= ov['iw'] + 1, ov)

    # 미리보기 캔버스가 실제로 그려지는지 (검정 아님)
    tab1 = page.evaluate("""() => { const c = document.getElementById('cv');
      const d = c.getContext('2d').getImageData(20, 20, 40, 40).data;
      let sum = 0; for (let i = 0; i < d.length; i += 4) sum += d[i] + d[i+1] + d[i+2];
      return sum; }""")
    log(f'[{label}] 2번 탭 미리보기 렌더(픽셀 합 {tab1})', tab1 > 0)

    log(f'[{label}] JS 에러 0건', len(errors) == 0, errors[:4])

    # 1번 탭 상단 캡처
    page.click('.tab:nth-child(1)')
    page.wait_for_timeout(500)
    page.screenshot(path=f'{OUT}/{label}_tab1_top.png')
    page.screenshot(path=f'{OUT}/{label}_tab1_full.png', full_page=True)
    page.close()
    browser.close()


with sync_playwright() as pw:
    run(pw, 'mobile390', 390, 844)
    run(pw, 'desktop', 1280, 900)

bad = [r for r in report if not r[1]]
print(f'\n-- {len(report) - len(bad)} PASS / {len(bad)} FAIL')
if bad:
    for r in bad:
        print('  FAIL', r[0], '::', r[2])
sys.exit(0 if not bad else 1)
