"""v3.9.18 실브라우저 검증 — 3D 공감·유형 프리셋이 사진 장수(N)에 맞춰 N컷 × 5초로 동작

① 사진 6장 → clipEnd 30.0 · 옵션/버튼/안내 라벨 '30초 · 6컷' · 자막 6컷
② 사진 5장으로 빼면 → 25.0 · '25초 · 5컷' (사진 추가/삭제 자동 최신화)
③ 마지막 컷(6번째)에만 하단 댓글 유도 바 — 4번째 컷(16초)에는 안 붙는다(픽셀로 비교)
④ 12장 → 60초(42초 상한 없음)
⑤ 스크린샷 저장
사용: python3 _dev/browser_verify_shorts_v3918.py [url|file]
"""
import os
import sys
from playwright.sync_api import sync_playwright

TARGET = sys.argv[1] if len(sys.argv) > 1 else os.path.abspath('shorts.html')
URL = TARGET if TARGET.startswith('http') else 'file://' + TARGET
OUT = '_dev/_verify_v3918'
os.makedirs(OUT, exist_ok=True)

MAKE_AND_LOAD = """async (n) => {
  const mk = (i) => {
    const c = document.createElement('canvas');
    c.width = 720; c.height = 1280;
    const g = c.getContext('2d');
    // 위 1/3은 밝은 색, 아래는 어두운 색 — 댓글 바(반투명 검정)가 올라가면 픽셀이 어두워진다
    g.fillStyle = '#f2f2f2'; g.fillRect(0, 0, 720, 520);
    g.fillStyle = ['#3b82f6','#22c55e','#f97316','#a855f7','#ef4444','#14b8a6'][i % 6];
    g.fillRect(0, 520, 720, 760);
    g.fillStyle = '#111'; g.font = 'bold 80px sans-serif';
    g.fillText('CUT ' + (i + 1), 200, 300);
    return c;
  };
  const files = [];
  for (let i = 0; i < n; i++) {
    const blob = await new Promise(r => mk(i).toBlob(r, 'image/png'));
    files.push(new File([blob], 'cut' + (i + 1) + '.png', { type: 'image/png' }));
  }
  await loadPhotos(files);
  return photos.length;
}"""

STATE = """() => ({
  n: photos.length,
  clipEnd: document.getElementById('clipEnd').value,
  opt: document.getElementById('p3dOpt').textContent,
  btn: document.getElementById('preset3dBtn').textContent,
  hint: document.getElementById('p3dHint').textContent,
  caps: (JSON.parse(document.getElementById('captionsJson').value || '[]') || []).length,
  hook2: document.getElementById('hook2').value,
  photoInfo: document.getElementById('photoInfo').textContent
})"""

BAR = """(t) => {
  document.getElementById('pinnedComment').value = '여러분 동반자는 몇 번? 댓글로 알려주세요!';
  drawFrame(t);
  const g = document.getElementById('cv').getContext('2d');
  const d = g.getImageData(360, 1100, 1, 1).data;   // 댓글 바(1074~1130) 안쪽
  return [d[0], d[1], d[2]];
}"""

fail = 0


def chk(name, cond, extra=''):
    global fail
    print(('PASS ' if cond else 'FAIL ') + name + (' :: ' + str(extra) if extra else ''))
    if not cond:
        fail += 1


with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={'width': 430, 'height': 932})
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(URL)
    pg.wait_for_timeout(800)

    pg.evaluate("() => { apply3DPreset(); }")
    n = pg.evaluate(MAKE_AND_LOAD, 6)
    chk('사진 6장 로드', n == 6, n)
    st = pg.evaluate(STATE)
    print('  state:', st)
    chk('6장 → clipEnd 30.0', st['clipEnd'] == '30.0', st['clipEnd'])
    chk('옵션 30초 · 6컷', '30초 · 6컷' in st['opt'], st['opt'])
    chk('버튼 30초 · 6컷 + 사진 6장', '30초 · 6컷' in st['btn'] and '사진 6장' in st['btn'], st['btn'])
    chk('안내 6컷 · 30초', '6컷 · 30초' in st['hint'], st['hint'])
    chk('자막 6컷', st['caps'] == 6, st['caps'])
    chk('훅 "유형 5가지" 로 동기', '유형 5가지' in st['hook2'], st['hook2'])
    chk('사진 정보 6장 · 총 30.0초', '6장' in st['photoInfo'] and '30.0초' in st['photoInfo'], st['photoInfo'])

    dark_mid = pg.evaluate(BAR, 16)      # 4번째 컷 — 예전 4컷 기준이면 여기가 마지막
    dark_last = pg.evaluate(BAR, 29)     # 6번째 컷 끝부분
    pg.screenshot(path=os.path.join(OUT, 'last_cut_6.png'))
    chk('4번째 컷(16초)에는 댓글 바 없음', dark_mid[0] > 150, dark_mid)
    chk('마지막 컷(29초)에 댓글 바 있음', dark_last[0] < 120, dark_last)
    chk('댓글 바가 마지막 컷에서만 어둡다', (dark_mid[0] - dark_last[0]) > 60, [dark_mid, dark_last])

    pg.evaluate("() => { removePhoto(5); }")
    pg.wait_for_timeout(200)
    st = pg.evaluate(STATE)
    chk('6→5장 clipEnd 25.0', st['clipEnd'] == '25.0', st['clipEnd'])
    chk('5장 라벨 25초 · 5컷', '25초 · 5컷' in st['opt'], st['opt'])
    chk('5장 자막 5컷', st['caps'] == 5, st['caps'])

    pg.evaluate("() => { clearPhotos(); }")
    pg.wait_for_timeout(200)
    pg.evaluate(MAKE_AND_LOAD, 12)
    st = pg.evaluate(STATE)
    chk('12장 → clipEnd 60.0 (42초 상한 없음)', st['clipEnd'] == '60.0', st['clipEnd'])
    chk('12장 라벨 60초 · 12컷', '60초 · 12컷' in st['opt'], st['opt'])
    chk('12장 자막 12컷', st['caps'] == 12, st['caps'])
    pg.evaluate(BAR, 59)
    pg.screenshot(path=os.path.join(OUT, 'last_cut_12.png'))

    chk('페이지 JS 오류 없음', not errs, errs[:3])
    b.close()

print('-- 실브라우저 검증', 'PASS' if fail == 0 else f'{fail} FAIL')
sys.exit(0 if fail == 0 else 1)
