import re, sys
import quickjs

# v3.9.18 검증 — 3D 공감·유형 프리셋이 '고정 4컷 20초'가 아니라 올린 사진 장수(N)에 자동으로 맞춰진다
#  ① 길이 = N × 5초 (4장 20 · 6장 30 · 8장 40 · 12장 60 · 20장 100 · 42초 상한 없음, 사진 없으면 20초)
#  ② 사진이 늘거나 줄면 clipEnd·컷 수·버튼/옵션/안내 라벨·1컷 제목 훅 "유형 N가지" 숫자가 같이 바뀐다
#  ③ 자막 샘플도 N컷으로 다시 맞춘다(컷 수와 다를 때만 · 직접/AI 자막은 유지)
#  ④ 마지막 컷 하단 댓글 유도 바는 4컷이 아니라 '마지막 컷(N번째)'에만 붙는다
#  ⑤ AI 프롬프트가 N컷 · (N×5)초 · 유형 (N-1)가지로 동적, 12장 넘으면 균등 샘플 안내
#  ⑥ 사진 장수 제한(PHOTO_MAX) 해제 · AI에 보내는 장수 상한은 유지(균등 샘플)
html_path = sys.argv[1] if len(sys.argv) > 1 else 'shorts.html'
html = open(html_path, encoding='utf-8').read()
scripts = re.findall(r'<script[^>]*>(.*?)</script>', html, re.S)
assert len(scripts) == 1, len(scripts)
src = scripts[0]

stub = re.search(r"stub = r'''(.*?)'''", open('_dev/test_shorts_3d.py', encoding='utf-8').read(), re.S).group(1)

tests = r'''
function T(name, fn){ try { fn(); print('PASS ' + name); } catch(e){ print('FAIL ' + name + ' :: ' + (e && e.message || e)); } }
function eq(a, b, msg){ if (a !== b) throw new Error((msg || '') + ' expected ' + b + ' got ' + a); }
function ok(v, msg){ if (!v) throw new Error(msg || 'false'); }
function has(s, k, msg){ if (String(s).indexOf(k) < 0) throw new Error((msg || '누락') + ': ' + k); }
function no(s, k, msg){ if (String(s).indexOf(k) >= 0) throw new Error((msg || '있으면 안 됨') + ': ' + k); }
function texts(){ return (__draw || []).filter(d => d.op === 'fillText').map(d => d.a); }
function findText(sub){ return texts().filter(t => String(t[0]).indexOf(sub) >= 0); }
function card(){ return { img:{ naturalWidth:900, naturalHeight:1200 }, dir:1, dir2:-1, url:'blob:c', promptEn: defaultCutPrompt(0), video:null }; }
function withPhotos(n){                    // 사진 n장을 넣은 상태(loadPhotos 가 끝난 것과 같은 상태)
  photos = [];
  for (let i = 0; i < n; i++) photos.push(card());
  const len = refitPhotoLength();
  sync3DCaptions(len, n);
  renderPhotos(); renderBeats();
  return len;
}
function caps(){ return JSON.parse(document.getElementById('captionsJson').value); }
function optTxt(){ return document.getElementById('p3dOpt').textContent; }
function btnTxt(){ return document.getElementById('preset3dBtn').textContent; }
function hintTxt(){ return document.getElementById('p3dHint').innerHTML; }

T('photoLen — 사진 1장 = 1컷 = 5초, 장수 제한·42초 상한 없음', function(){
  eq(photoLen(1), 5, '1장'); eq(photoLen(4), 20, '4장'); eq(photoLen(6), 30, '6장');
  eq(photoLen(8), 40, '8장'); eq(photoLen(12), 60, '12장'); eq(photoLen(20), 100, '20장');
  eq(photoLen(30), 150, '30장도 그대로');
  ok(PHOTO_MAX === Infinity, 'PHOTO_MAX 는 제한 없음: ' + PHOTO_MAX);
});

T('사진 없이 프리셋 — 기본 4장 기준 25초 · 라벨은 (사진 컷 맞춤)', function(){
  photos = [];
  apply3DPreset();
  eq(document.getElementById('clipEnd').value, '25.0', '기본 길이');
  eq(caps().length, 5, '기본 자막 5컷(제목 1 + 유형 4)');
  has(optTxt(), '사진 컷 맞춤', '옵션 라벨');
  has(btnTxt(), '사진 컷 맞춤', '버튼 라벨');
  has(hintTxt(), '1장 = 1유형 × 5초', '안내문');
});

T('4장 → 제목 1 + 유형 4 = 25초', function(){
  apply3DPreset();
  const len = withPhotos(4);
  eq(len, 25, 'len'); eq(document.getElementById('clipEnd').value, '25.0', 'clipEnd');
  eq(caps().length, 5, '자막 5컷'); eq(caps()[4].end, 25, '마지막 컷 끝');
  has(optTxt(), '25초 · 유형 4', '옵션'); has(btnTxt(), '지금 사진 4장', '버튼');
  has(hintTxt(), '사진 <b>4장</b>', '안내'); has(hintTxt(), '유형 4컷 · 25초', '안내 컷수');
});

T('6장 → 제목 1 + 유형 6 = 35초', function(){
  apply3DPreset();
  const len = withPhotos(6);
  eq(len, 35, 'len'); eq(document.getElementById('clipEnd').value, '35.0', 'clipEnd');
  eq(caps().length, 7, '자막 7컷');
  eq(caps()[6].end, 35, '마지막 컷 끝');
  eq(caps()[1].start, 5, '컷당 5초'); eq(caps()[5].start, 25, '6컷 시작');
  has(optTxt(), '35초 · 유형 6', '옵션'); has(btnTxt(), '35초 · 유형 6', '버튼');
  has(hintTxt(), '유형 6컷 · 35초', '안내');
});

T('8장 → 45초', function(){
  apply3DPreset(); eq(withPhotos(8), 45, 'len');
  eq(caps().length, 9, '자막 9컷'); has(optTxt(), '45초 · 유형 8', '옵션');
});

T('12장 → 65초 (42초 상한 없음)', function(){
  apply3DPreset(); eq(withPhotos(12), 65, 'len');
  eq(caps().length, 13, '자막 13컷'); eq(caps()[12].end, 65, '마지막 컷 끝');
  has(optTxt(), '65초 · 유형 12', '옵션');
  const r = getClipRange(); eq(r[0], 0, 'clipStart'); eq(r[1], 65, '42초로 잘리지 않는다');
});

T('20장 → 105초 · 컷당 5초', function(){
  apply3DPreset(); eq(withPhotos(20), 105, 'len');
  eq(caps().length, 21, '자막 21컷'); eq(caps()[20].end, 105, '마지막 컷 끝');
  has(optTxt(), '105초 · 유형 20', '옵션');
  ok(getClipRange()[1] >= 105, 'clip 범위가 105초 이상: ' + getClipRange()[1]);
});

T('사진을 빼면 컷 수·총 길이도 그만큼 줄어든다 (6장 → 5장)', function(){
  apply3DPreset(); withPhotos(6);
  removePhoto(5);
  eq(photos.length, 5, '사진 5장');
  eq(document.getElementById('clipEnd').value, '30.0', 'clipEnd');
  eq(caps().length, 6, '자막 6컷');
  has(optTxt(), '30초 · 유형 5', '옵션');
  removePhoto(4); removePhoto(3);
  eq(document.getElementById('clipEnd').value, '20.0', '3장 → 20초');
});

T('사진을 다 빼면 기본 4장 25초로 되돌아간다', function(){
  apply3DPreset(); withPhotos(6);
  clearPhotos();
  eq(photos.length, 0, '사진 0장');
  eq(document.getElementById('clipEnd').value, '25.0', 'clipEnd');
  eq(caps().length, 5, '자막 5컷');
  has(optTxt(), '사진 컷 맞춤', '옵션');
});

T('1컷 제목 훅 "유형 N가지" 숫자도 장수에 맞춰진다 (직접 쓴 문구는 유지)', function(){
  apply3DPreset();
  document.getElementById('hook2').value = '꼭 있는 유형 3가지 🚩';
  withPhotos(6);
  eq(document.getElementById('hook2').value, '꼭 있는 유형 6가지 🚩', '6장 → 6가지');
  withPhotos(10);
  eq(document.getElementById('hook2').value, '꼭 있는 유형 10가지 🚩', '10장 → 10가지');
  document.getElementById('hook2').value = '회식 자리 꼭 있는 유형들 😶';
  withPhotos(4);
  eq(document.getElementById('hook2').value, '회식 자리 꼭 있는 유형들 😶', '직접 문구 유지');
});

T('자막이 이미 N컷과 맞으면 안 건드린다 (AI·직접 자막 보존)', function(){
  apply3DPreset();
  withPhotos(4);
  const mine = [{ start:0, end:5, lines:['내 제목','내 부제 🚩'] }];
  for (let i = 1; i <= 4; i++) mine.push({ start:i*5, end:(i+1)*5, lines:['내 유형 '+i,'설명 😀'] });
  document.getElementById('captionsJson').value = JSON.stringify(mine);
  sync3DCaptions(25, 4);
  eq(caps()[0].lines[0], '내 제목', '내 자막 유지');
  withPhotos(6);
  eq(caps().length, 7, '장수가 바뀌면 샘플로 다시');
});

T('비트시트 — 10장이면 제목 훅 + ①~⑩ 11칩', function(){
  apply3DPreset(); withPhotos(10);
  const h = document.getElementById('beatSheet').innerHTML;
  has(h, '제목 훅', '1컷');
  has(h, '① 유형', '2컷'); has(h, '⑩ 유형', '11컷');
  no(h, '⑪ 유형', '12컷은 없음');
  has(h, '총 55.0초', '총 길이');
});

T('마지막 컷 댓글 유도 바 — 4컷이 아니라 6번째 컷(마지막)에만 붙는다', function(){
  apply3DPreset();
  withPhotos(6);
  document.getElementById('pinnedComment').value = '여러분 동반자는 몇 번? 댓글로 알려주세요!';
  __draw.length = 0; drawFrame(5 * 3 + 1);          // 16초(사진 4) — 마지막이 아님
  eq(findText('동반자').length, 0, '중간 컷에는 안 붙음');
  __draw.length = 0; drawFrame(34);                 // 마지막 슬롯(30~35초) 끝부분
  eq(findText('동반자').length, 1, '마지막 컷에 붙음');
  __draw.length = 0; drawFrame(30.6);               // 마지막 슬롯 시작 — 아직 안 붙음
  eq(findText('동반자').length, 0, '마지막 컷이라도 끝부분 전에는 숨김');
});

T('AI 프롬프트 — 6장이면 7컷 · 35.0초 · 유형 6가지', function(){
  apply3DPreset(); withPhotos(6);
  const p = buildPrompt3D(35, 6);
  has(p, '사진 6장을 1장도 버리지 않습니다', '컷 구성');
  has(p, '35.0초', '총 길이');
  has(p, '유형 6가지', '유형 개수');
  has(p, 'captions는 정확히 7개', '자막 개수');
  has(p, 'cuts는 사진 6장과 똑같은 수', 'cuts 개수');
  no(p, 'N가지', '문자 N 남지 않음');
  ok(p.indexOf('"clip_end": 35.0') >= 0, 'JSON clip_end 35.0');
});

T('AI 프롬프트 — 4장이면 제목 1 + 유형 4 = 25초', function(){
  apply3DPreset(); withPhotos(4);
  const p = buildPrompt3D(25, 4);
  has(p, '사진 4장을 1장도 버리지 않습니다', '구성'); has(p, '유형 4가지', '4가지'); has(p, '25.0초', '25초');
  has(p, 'captions는 정확히 5개', '자막 5개');
});

T('AI 프롬프트 — 15장(12장 초과)이면 균등 샘플 안내 + 유형 15가지', function(){
  apply3DPreset(); withPhotos(15);
  const p = buildPrompt3D(80, 15);
  has(p, '사진 15장을 1장도 버리지 않습니다', '15장 구성');
  has(p, '80.0초', '80초');
  has(p, '15장이라 그중 12장만', '샘플 안내');
  has(p, '유형 15가지', '15가지');
});

T('사진 1~20장 · 어떤 장수든 미리보기 무예외', function(){
  apply3DPreset();
  for (let n = 1; n <= 20; n++) {
    withPhotos(n);
    eq(document.getElementById('clipEnd').value, ((n + 1) * 5).toFixed(1), n + '장 길이');
    eq(caps().length, n + 1, n + '장 자막 수(제목+유형)');
    for (let t = 0; t < (n + 1) * 5; t += 2.5) { __draw.length = 0; drawFrame(t); }
  }
});
'''

ctx = quickjs.Context()
try:
    ctx.eval(stub + '\n' + src + '\n' + tests)
except Exception as e:
    print('EVAL ERROR:', type(e).__name__, e)
    try:
        print('\n'.join(ctx.get('__log')))
    except Exception:
        pass
    sys.exit(1)

n = ctx.eval('globalThis.__log.length')
log = [ctx.eval(f'globalThis.__log[{i}]') for i in range(n)]
log = [x for x in log if x]
for line in log:
    print(line)
pass_n = sum(1 for l in log if l.startswith('PASS'))
fail_n = [l for l in log if l.startswith('FAIL')]
print(f'-- {pass_n} PASS / {len(fail_n)} FAIL')

# ── 마크업·소스 검사 ──
index_html = open('index.html', encoding='utf-8').read()
readme = open('README.md', encoding='utf-8').read()
fail_markup = 0


def chk(name, cond):
    global fail_markup
    print(('PASS ' if cond else 'FAIL ') + '[markup] ' + name)
    if not cond:
        fail_markup += 1


chk('사진 선택 라벨 — 장수 제한 없음', '🖼️ 사진 선택 (장수 제한 없음' in html)
chk('PHOTO_MAX = Infinity', 'const PHOTO_MAX = Infinity' in src)
chk('PHOTO_AI_MAX 는 그대로', 'const PHOTO_AI_MAX = 12' in src)
chk('옵션 라벨 기본값 (사진 컷 맞춤) · id=p3dOpt',
    'id="p3dOpt"' in html and '🎬 3D 공감·유형 3가지 (사진 컷 맞춤)</option>' in html)
chk('옛 라벨 (20초) 제거', '(20초)' not in html)
chk('버튼 라벨 (사진 컷 맞춤) 프리셋', '(사진 컷 맞춤) 프리셋</button>' in html)
chk('안내문 1장 = 1컷 × 5초', '1장 = 1컷 × 5초' in html)
chk('JS photoLen 함수', 'function photoLen(n)' in src and 'function refitPhotoLength()' in src)
chk('JS fit3DLength → refitPhotoLength', 'function fit3DLength() { return refitPhotoLength(); }' in src)
chk('JS update3DUI 가 옵션·버튼·안내·훅2 갱신', 'function update3DUI()' in src and
    "getElementById('p3dOpt')" in src and "getElementById('preset3dBtn')" in src)
chk('JS sync3DCaptions', 'function sync3DCaptions(' in src)
chk('loadPhotos 가 photoFlowLen(n) 사용 (3D는 N+1컷)', 'const len = photoFlowLen(n);' in src)
chk('removePhoto 가 refitPhotoLength', re.search(r'function removePhoto\(i\)[\s\S]{0,700}refitPhotoLength\(\)', src) is not None)
chk('clearPhotos 가 refitPhotoLength', re.search(r'function clearPhotos\(\)[\s\S]{0,900}refitPhotoLength\(\)', src) is not None)
chk('getClipRange 사진 모드 상한 = photoMaxLen()', 'const max = photo ? photoMaxLen() :' in src)
chk('AI 적용 후 사진은 (N+1)×5초 고정(42초 강제 제외)',
    "if (mode === 'photo') ce = cs + photoFlowLen(Math.max(1, photos.length));" in src)
chk('buildPrompt3D 유형 types = n (사진 1장도 버리지 않음)', 'const types = n;' in src)
chk('buildPrompt3D 12장 초과 균등 샘플 안내', 'PHOTO_AI_MAX}장만 같은 간격으로 골라' in src)
chk('photoParts 균등 샘플', 'picks.push(Math.round(k * (all.length - 1)' in src)
chk('clipEnd 라벨 — 사진 1장 = 1컷 × 5초', '사진 1장 = 1컷 × 5초' in src)
chk('사용설명서 — 장수 제한 없이', '사진은 <b>장수 제한 없이</b>' in html)
chk('사용설명서 — N컷 × 5초', 'N컷 × 5초' in html)
chk('사용설명서 — 42초 상한 없음', '42초 상한 없음' in html)
chk('index.html v3.9.18 이상', 'Park Lab AI Office v3.9.18' in index_html or 'Park Lab AI Office v3.9.19' in index_html or 'Park Lab AI Office v3.9.20' in index_html or 'Park Lab AI Office v3.9.21' in index_html or ('Park Lab AI Office v3.9.22' in index_html or ('Park Lab AI Office v3.9.23' in index_html or 'Park Lab AI Office v3.9.24' in index_html)))
chk('index.html 업데이트 내역 v3.9.18', 'ai-office v3.9.18' in index_html)
chk('README.md v3.9.18 섹션', '## v3.9.18' in readme)
chk('README.md 현행 버전 표기', 'v3.9.18' in readme.split('\n')[2] or 'v3.9.19' in readme.split('\n')[2] or 'v3.9.21' in readme.split('\n')[2] or 'v3.9.22' in readme.split('\n')[2])

sys.exit(0 if (not fail_n and fail_markup == 0) else 1)
