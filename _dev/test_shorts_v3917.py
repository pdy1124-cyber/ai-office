import re, sys
import quickjs

# v3.9.17 검증 — '2. 미리보기 · 저장' + 캔버스 렌더러의 화면 맞춤 모드
#  ① 토글 2종 — 📱 꽉 채우기(cover · 기본, 기존 동작) / 🖼️ 원본 안 잘리게(contain · 검정 여백)
#  ② 자리 — 2번 탭(#p1) 안, 캔버스(#cv) 위
#  ③ contain 기하 — 1:1 은 720×720 중앙(y=280) · 4:5 는 720×900(y=190) · 16:9 는 720×405(y=437.5)
#     → 어떤 비율이든 그린 사각형이 720×1280 밖으로 넘지 않는다(양옆·위아래 잘림 0)
#  ④ cover 기본 — 3D 프리셋 1:1 사진은 예전처럼 화면을 가득(960×1280) 채운다(기존 동작 불변)
#  ⑤ 상단 흰+노랑 자막 — 위쪽 검정 여백(1:1 → 280px) 안으로 올라가 본문과 안 겹친다
#  ⑥ 하단 댓글 유도 바 — 아래 검정 여백 안으로(1:1 → y=1112)
#  ⑦ 영상 — drawVideoCover 가 contain 이면 Math.min(=절대 안 잘림), cover 면 Math.max
#  ⑧ 표준 템플릿(3:2 중간 창)도 같은 토글을 따름 — contain 1:1 = 480×480 중앙(x=120)
#  ⑨ 자동 추천 안내 — aspect > 0.75(1:1·가로)면 팁 표시, 세로(9:16)면 숨김 · 자동 전환은 안 함
#  ⑩ 마크업·버전 — 버튼 라벨·팁 문구·CSS · 사용설명서 v3.9.17 · index.html·README.md v3.9.17
html_path = sys.argv[1] if len(sys.argv) > 1 else 'shorts.html'
html = open(html_path, encoding='utf-8').read()
scripts = re.findall(r'<script[^>]*>(.*?)</script>', html, re.S)
assert len(scripts) == 1, len(scripts)
src = scripts[0]

stub = re.search(r"stub = r'''(.*?)'''", open('_dev/test_shorts_3d.py', encoding='utf-8').read(), re.S).group(1)

tests = r'''
function T(name, fn){ try { fn(); print('PASS ' + name); } catch(e){ print('FAIL ' + name + ' :: ' + (e && e.message || e)); } }
function eq(a, b, msg){ if (a !== b) throw new Error((msg || '') + ' expected ' + b + ' got ' + a + ' :: ' + JSON.stringify(a)); }
function near(a, b, tol, msg){ if (Math.abs(a - b) > (tol == null ? 0.51 : tol)) throw new Error((msg || '') + ' expected ' + b + ' got ' + a); }
function ok(v, msg){ if (!v) throw new Error(msg || 'false'); }
function imgs(){ return (__draw || []).filter(d => d.op === 'drawImage').map(d => d.a); }
function texts(){ return (__draw || []).filter(d => d.op === 'fillText').map(d => d.a); }
function rects(){ return (__draw || []).filter(d => d.op === 'fillRect').map(d => d.a); }
function findText(sub){ return texts().filter(t => String(t[0]).indexOf(sub) >= 0); }
function lastImg(){ const a = imgs(); return a.length ? a[a.length - 1] : null; }
function card(w, h){
  return { img:{ naturalWidth:w, naturalHeight:h }, dir:1, dir2:-1, url:'blob:c', promptEn: defaultCutPrompt(0), video:null };
}
function four(w, h){
  photos = [];
  for (let i = 0; i < 4; i++) photos.push(card(w, h));
  document.getElementById('clipStart').value = 0;
  document.getElementById('clipEnd').value = '20';
  renderPhotos(); renderBeats();
}
function insideAll(){                       // 모든 drawImage 사각형이 720×1280 안에 있는가
  return imgs().every(a => a[0] >= -0.01 && a[1] >= -0.01 && a[0] + a[2] <= 720.01 && a[1] + a[3] <= 1280.01);
}

T('기본값 — fitMode 는 cover(기존 동작)', function(){
  eq(fitMode, 'cover', 'boot fitMode');
  eq(FIT_TIP_MIN_ASPECT, 0.75, 'FIT_TIP_MIN_ASPECT');
  eq(FIT_CONTAIN_ZOOM, 1.0, 'FIT_CONTAIN_ZOOM');
});

T('cover 기본 — 3D 프리셋 1:1 사진은 예전처럼 화면을 가득 채운다', function(){
  apply3DPreset(); four(1000, 1000);
  __draw.length = 0; drawFrame(1.0);
  const big = imgs().filter(a => a[2] >= 959 && a[3] >= 1279);
  if (!big.length) throw new Error('cover 풀블리드(960×1280) 없음: ' + JSON.stringify(imgs()));
});

T('contain — 1:1 카드뉴스는 720×720 중앙(y=280) · 양옆 잘림 0', function(){
  apply3DPreset(); four(1000, 1000);
  eq(setFit('contain', null), 'contain', 'setFit 반환');
  eq(fitMode, 'contain', 'fitMode');
  __draw.length = 0; drawFrame(1.0);
  const a = lastImg();
  near(a[0], 0, 0.01, 'x'); near(a[1], 280, 0.01, 'y'); near(a[2], 720, 0.01, 'w'); near(a[3], 720, 0.01, 'h');
  ok(insideAll(), 'contain 인데 캔버스 밖으로 넘침: ' + JSON.stringify(imgs()));
});

T('contain — 4:5(800×1000)는 720×900 중앙(y=190)', function(){
  apply3DPreset(); four(800, 1000); setFit('contain', null);
  __draw.length = 0; drawFrame(1.0);
  const a = lastImg();
  near(a[1], 190, 0.01, 'y'); near(a[2], 720, 0.01, 'w'); near(a[3], 900, 0.01, 'h');
  ok(insideAll(), 'contain 4:5 넘침');
});

T('contain — 16:9 가로도 720×405 전체가 다 보인다(양옆 잘림 0)', function(){
  apply3DPreset(); four(1920, 1080); setFit('contain', null);
  __draw.length = 0; drawFrame(1.0);
  const a = lastImg();
  near(a[1], 437.5, 0.01, 'y'); near(a[2], 720, 0.01, 'w'); near(a[3], 405, 0.01, 'h');
});

T('contain — 상단 흰+노랑 자막이 위 검정 여백(0~280) 안으로 올라간다', function(){
  apply3DPreset(); four(1000, 1000); setFit('contain', null);
  __draw.length = 0; drawFrame(1.0);
  const t1 = findText('골프카트 탈 때'), t2 = findText('꼭 있는 유형 4가지');
  if (!t1.length) throw new Error('1줄 없음');
  if (!t2.length) throw new Error('2줄 없음');
  const band = fitBands(1.0, BOX_FULL).top;
  eq(Math.round(band), 280, 'band');
  ok(t1[0][2] >= 0, 'y<0');
  ok(t1[0][2] + 54 <= band, '1줄이 사진 위로 내려옴: ' + t1[0][2]);
  ok(t2[0][2] + 54 <= band, '2줄이 사진 위로 내려옴: ' + t2[0][2]);
  eq(t1[0][4], '#ffffff', '1줄 색'); eq(t2[0][4], '#FFE135', '2줄 색');
});

T('contain — 4:5 도 자막이 위 여백(190) 안에서 작아져 들어간다', function(){
  apply3DPreset(); four(800, 1000); setFit('contain', null);
  __draw.length = 0; drawFrame(1.0);
  const t1 = findText('골프카트 탈 때'), t2 = findText('꼭 있는 유형 4가지');
  if (!t1.length || !t2.length) throw new Error('자막 없음');
  ok(t2[0][2] + 30 <= 190, '4:5 자막이 사진 위로 내려옴: ' + t2[0][2]);
  ok(t1[0][2] >= 0, 'y<0');
});

T('contain — 배지가 있으면 자막은 배지 아래(104px~)에서 시작', function(){
  apply3DPreset(); four(1000, 1000); setFit('contain', null);
  document.getElementById('badge').value = 'GOLF · 20s';
  __draw.length = 0; drawFrame(1.0);
  const t1 = findText('골프카트 탈 때');
  if (!t1.length) throw new Error('자막 없음');
  ok(t1[0][2] >= 100, '배지와 겹침: ' + t1[0][2]);
  ok(t1[0][2] + 54 <= 280, '여백 밖: ' + t1[0][2]);
  document.getElementById('badge').value = '';
});

T('contain — 하단 댓글 유도 바도 아래 검정 여백 안으로', function(){
  apply3DPreset(); four(1000, 1000); setFit('contain', null);
  __draw.length = 0; drawFrame(19.0);
  const bar = rects().filter(r => r[2] === 640 && r[3] === 56);
  if (!bar.length) throw new Error('댓글 바 없음: ' + JSON.stringify(rects()));
  ok(bar[0][1] >= 1000, '바가 사진(끝 1000) 위에 걸침: ' + bar[0][1]);
  ok(bar[0][1] + 56 <= 1280, '바가 캔버스 밖');
  const bt = findText('댓글로 알려주세요');
  if (!bt.length) throw new Error('바 글씨 없음');
  ok(bt[bt.length - 1][2] > bar[0][1] && bt[bt.length - 1][2] < bar[0][1] + 56, '글씨가 바 밖');
});

T('cover — 댓글 바는 예전 그대로 1074', function(){
  apply3DPreset(); four(1000, 1000); setFit('cover', null);
  __draw.length = 0; drawFrame(19.0);
  const bar = rects().filter(r => r[1] === 1074 && r[2] === 640 && r[3] === 56);
  if (!bar.length) throw new Error('1074 바 없음: ' + JSON.stringify(rects()));
});

T('drawVideoCover — contain 은 Math.min(안 잘림) · cover 는 Math.max', function(){
  const v = { videoWidth: 1920, videoHeight: 1080 };
  setFit('contain', null);
  __draw.length = 0; drawVideoCover(v, 720, 480, 0, 300, 1);
  let a = lastImg();
  near(a[2], 720, 0.01, 'contain w'); near(a[3], 405, 0.01, 'contain h');
  near(a[1], 300 + (480 - 405) / 2, 0.01, 'contain y');
  setFit('cover', null);
  __draw.length = 0; drawVideoCover(v, 720, 480, 0, 300, 1);
  a = lastImg();
  near(a[3], 480, 0.01, 'cover h'); near(a[0], (720 - 853.33) / 2, 0.5, 'cover x(넘침 허용)');
});

T('표준 템플릿(3:2 중간 창) — contain 1:1 은 480×480 중앙(x=120)', function(){
  document.getElementById('capStyle').value = 'std';
  document.getElementById('clipStart').value = 0;
  document.getElementById('clipEnd').value = '8';
  photos = [card(1000, 1000)];
  renderPhotos(); renderBeats();
  setFit('contain', null);
  __draw.length = 0; drawFrame(1.0);
  const a = lastImg();
  near(a[0], 120, 0.01, 'x'); near(a[1], 300, 0.01, 'y'); near(a[2], 480, 0.01, 'w'); near(a[3], 480, 0.01, 'h');
  setFit('cover', null);
  __draw.length = 0; drawFrame(1.0);
  const b = lastImg();
  ok(b[2] > 480, 'cover 는 창을 채워야: ' + JSON.stringify(b));
});

T('자동 추천 — 가로/정사각(>0.75)이면 팁, 세로면 숨김 · 자동 전환 없음', function(){
  setFit('cover', null);
  apply3DPreset(); four(1000, 1000);
  eq(updateFitTip(), true, '1:1 추천');
  eq(fitMode, 'cover', '추천만 하고 자동 전환은 안 함');
  four(720, 1280);
  eq(updateFitTip(), false, '9:16 은 추천 없음');
  four(1080, 1536);                        // 0.70 ≈ 4:5 보다 세로 — 추천 없음
  eq(updateFitTip(), false, '4:5(0.70) 는 기준 밖');
  four(800, 1000);                         // 0.80 → 추천
  eq(updateFitTip(), true, '4:5(0.80) 추천');
  setFit('contain', null);
  eq(updateFitTip(), false, '이미 켜면 추천 숨김');
  setFit('cover', null);
});

T('setFit 토글 — 두 버튼 상태가 서로 배타적으로 바뀐다', function(){
  const cover = document.getElementById('fitCover'), contain = document.getElementById('fitContain');
  let log = [];
  cover.classList = { add(c){ log.push('cover+' + c); }, remove(c){ log.push('cover-' + c); }, toggle(){}, contains(){ return false; } };
  contain.classList = { add(c){ log.push('contain+' + c); }, remove(c){ log.push('contain-' + c); }, toggle(){}, contains(){ return false; } };
  setFit('contain', contain);
  ok(log.indexOf('contain+on') >= 0, 'contain on 없음: ' + log.join(','));
  ok(log.indexOf('cover-on') >= 0, 'cover off 없음: ' + log.join(','));
  log = [];
  setFit('cover', cover);
  ok(log.indexOf('cover+on') >= 0, 'cover on 없음: ' + log.join(','));
  ok(log.indexOf('contain-on') >= 0, 'contain off 없음: ' + log.join(','));
  eq(fitMode, 'cover', 'fitMode 복귀');
});

T('contain 상태에서 전 구간 무예외 (사진 1~20장 · 비율 섞임)', function(){
  setFit('contain', null);
  apply3DPreset();
  photos = [card(1000,1000), card(800,1000), card(1920,1080), card(720,1280)];
  document.getElementById('clipStart').value = 0;
  document.getElementById('clipEnd').value = '20';
  renderPhotos(); renderBeats();
  for (let t = 0; t <= 20; t += 0.5) { __draw.length = 0; drawFrame(t); ok(insideAll(), 't=' + t + ' 에서 잘림: ' + JSON.stringify(imgs())); }
  setFit('cover', null);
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

# ── 마크업·CSS·소스 검사 ──
index_html = open('index.html', encoding='utf-8').read()
readme = open('README.md', encoding='utf-8').read()
css = html[html.index('<style>'):html.index('</style>')]
fail_markup = 0


def chk(name, cond):
    global fail_markup
    print(('PASS ' if cond else 'FAIL ') + '[markup] ' + name)
    if not cond:
        fail_markup += 1


p1 = html.index('id="p1"')
fit = html.index('id="fitBox"')
cv = html.index('id="cv"')
chk('화면 맞춤 토글이 2번 탭(#p1) 안 · 캔버스 바로 위', p1 < fit < cv)
chk('토글 그룹 #fitSeg', 'class="fitseg" id="fitSeg"' in html)
chk('버튼 2개 (fitCover · fitContain)', 'id="fitCover"' in html and 'id="fitContain"' in html)
chk('기본값 = 📱 꽉 채우기 (on)', 'class="on" id="fitCover"' in html and '📱 꽉 채우기 (9:16)' in html)
chk('두 번째 = 🖼️ 원본 안 잘리게 (검정 여백)', '🖼️ 원본 안 잘리게' in html and '(검정 여백)' in html)
chk('setFit 연결 (두 버튼)', html.count("onclick=\"setFit('cover'") >= 1 and html.count("onclick=\"setFit('contain'") >= 2)
chk('자동 추천 팁 #fitTip + 문구', 'id="fitTip"' in html and
    '가로/정사각 이미지가 감지됐습니다' in html and '글자가 안 잘립니다' in html)
chk('팁에서 바로 켜는 버튼', '지금 원본 안 잘리게로 보기' in html)
chk('지금 모드 표시 #fitNow', 'id="fitNow"' in html and '지금 모드 · 📱 꽉 채우기 (9:16)' in html)
chk('CSS .fitseg 버튼', re.search(r'\.fitseg button \{([^}]*)\}', css) is not None)
chk('CSS 켜진 원본 모드 강조', '#fitContain.on' in css and '#eab308' in css)
chk('CSS .fittip (숨김 → .on)', re.search(r'\.fittip \{([^}]*)\}', css).group(1).find('display:none') >= 0 and
    '.fittip.on' in css)

chk('JS let fitMode = cover', "let fitMode = 'cover'" in src)
chk('JS FIT_TIP_MIN_ASPECT = 0.75', 'const FIT_TIP_MIN_ASPECT = 0.75' in src)
chk('JS FIT_CONTAIN_ZOOM = 1.0', 'const FIT_CONTAIN_ZOOM = 1.0' in src)
chk('JS FIT_BAND_MIN', 'const FIT_BAND_MIN = 120' in src)
chk('containRect = Math.min', re.search(r'function containRect\([^)]*\) \{[^}]*Math\.min', src, re.S) is not None)
chk('fitBands 위·아래·좌·우 여백', 'function fitBands(' in src and 'top: dv' in src and 'left: dhz' in src)
chk('drawPhotoKen contain 분기', re.search(r'function drawPhotoKen\([^)]*\) \{.*?fitMode === .contain.', src, re.S) is not None)
chk('drawVideoCover cover/contain 분기', 'fitMode === \'contain\' ? Math.min : Math.max' in src)
chk('drawCutAt 영상 컷도 contain 이면 안 밀기', "fitMode === 'contain' ? 1 : 1 + 0.03 * p" in src)
chk('표준 템플릿 중간 창도 토글 따름', "const scale = (fitMode === 'contain' ? Math.min : Math.max)" in src)
chk('상단 자막 여백 배치 placeTopInBand3D', 'function placeTopInBand3D(' in src and 'placeTopInBand3D(lines, band)' in src)
chk('댓글 바 여백 배치', 'let barY = 1074' in src and 'barY + 28' in src)
chk('updateFitTip 연결 — renderPhotos·setMode·영상 로드',
    src.count('updateFitTip()') >= 3)

chk('사용설명서 v3.9.17 항목', '화면 맞춤' in html and 'v3.9.17' in html)
chk('index.html v3.9.17 이상', ('Park Lab AI Office v3.9.17' in index_html) or ('Park Lab AI Office v3.9.18' in index_html) or ('Park Lab AI Office v3.9.19' in index_html) or ('Park Lab AI Office v3.9.20' in index_html) or ('Park Lab AI Office v3.9.21' in index_html or ('Park Lab AI Office v3.9.22' in index_html or ('Park Lab AI Office v3.9.23' in index_html or 'Park Lab AI Office v3.9.24' in index_html))) or (('Park Lab AI Office v3.9.22' in index_html or ('Park Lab AI Office v3.9.23' in index_html or 'Park Lab AI Office v3.9.24' in index_html))))
chk('index.html 업데이트 내역 v3.9.17', 'ai-office v3.9.17 쇼츠 화면 맞춤' in index_html)
chk('README.md v3.9.17 섹션', '## v3.9.17 화면 맞춤' in readme)
chk('README.md 현행 버전 표기', any(v in readme.split('\n')[2] for v in ('v3.9.17','v3.9.18','v3.9.19','v3.9.21','v3.9.22')))

sys.exit(0 if (not fail_n and fail_markup == 0) else 1)
