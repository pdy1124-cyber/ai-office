"""v3.9.21 검증 — 3D 공감·유형: 1컷 제목 + 사진 1~N 전부 ①~N (사진 1장도 버리지 않음)

대표 지적: "그럼 첫번째 사진을 못쓰잖아 / 첫번째 사진은 제목 5초, 다음 본 훅 5초로 하는게 맞는듯"
- 타임라인 (N+1)×5초: 0~5초 사진1+제목 · 5~10초 사진1+① · k*5~(k+1)*5초 사진 k + captions[k]
- 길이: 4장 25 · 6장 35 · 8장 45 · 20장 105초, 사진 없으면 기본 4장 25초
- buildPrompt3D: captions 정확히 N+1개, captions[k] = [사진 k] 의 k번 유형 (1:1), 표지에는 번호 금지
- default3DCaptions / sync3DCaptions 도 N+1컷
- 렌더 프레임 실측: 0.5s 사진1+제목 · 5.5s 사진1+① · 10.5s 사진2+② · 20.5s 사진4+④
- 회귀: 일반 사진 모드는 그대로 N×5초, cuts 1:1 유지

사용: python3 _dev/test_shorts_v3921.py [shorts.html]
"""
import re
import sys
import quickjs

html_path = sys.argv[1] if len(sys.argv) > 1 else 'shorts.html'
html = open(html_path, encoding='utf-8').read()
scripts = re.findall(r'<script[^>]*>(.*?)</script>', html, re.S)
assert len(scripts) == 1, len(scripts)
src = scripts[0]
index_html = open('index.html', encoding='utf-8').read()
readme = open('README.md', encoding='utf-8').read()

stub = re.search(r"stub = r'''(.*?)'''", open('_dev/test_shorts_3d.py', encoding='utf-8').read(), re.S).group(1)
# drawImage 가 어느 사진을 그렸는지(__pid)까지 기록하도록 스텁만 살짝 바꾼다
old_draw = "    drawImage(){ const a = Array.prototype.slice.call(arguments); rec('drawImage', a.slice(1)); },"
new_draw = "    drawImage(){ const a = Array.prototype.slice.call(arguments); rec('drawImage', [a[0] && a[0].__pid].concat(a.slice(1))); },"
assert stub.count(old_draw) == 1
stub = stub.replace(old_draw, new_draw)

tests = r'''
function T(name, fn){ try { fn(); print('PASS ' + name); } catch(e){ print('FAIL ' + name + ' :: ' + (e && e.message || e)); } }
function has(s, k, msg){ if (String(s).indexOf(k) < 0) throw new Error((msg || '누락') + ': ' + k); }
function no(s, k, msg){ if (String(s).indexOf(k) >= 0) throw new Error((msg || '있으면 안 됨') + ': ' + k); }
function eq(a, b, msg){ if (a !== b) throw new Error((msg || '') + ' expected ' + b + ' got ' + a); }
function ok(v, msg){ if (!v) throw new Error(msg || 'false'); }
function texts(){ return (__draw || []).filter(d => d.op === 'fillText').map(d => d.a); }
function findText(sub){ return texts().filter(t => String(t[0]).indexOf(sub) >= 0); }
function rrects(){ return (__draw || []).filter(d => d.op === 'roundRect').map(d => d.a); }
function imgs(){ return (__draw || []).filter(d => d.op === 'drawImage').map(d => d.a); }
function drawnPhoto(){ for (const a of imgs()) if (a && a[0]) return a[0]; return 0; }   // 그 프레임의 배경 사진(__pid)
function photoId(k){                                                                    // 1부터 시작하는 사진 번호
  photos.push({ img:{ naturalWidth:900, naturalHeight:1200, __pid: k + 1 }, dir: 1, dir2: -1,
                url:'blob:p' + k, promptEn: defaultCutPrompt(0), video:null });
}
function caps(){ return JSON.parse(document.getElementById('captionsJson').value); }
function fourPhotos(){
  photos = [];
  for (let i = 0; i < 4; i++) photoId(i);
  document.getElementById('clipEnd').value = '25.0';
  document.getElementById('hook1').value = '골프카트 탈 때';
  document.getElementById('hook2').value = '꼭 있는 유형 4가지 🚩';
  document.getElementById('captionsJson').value = JSON.stringify(default3DCaptions(25, 4), null, 2);
  renderPhotos(); renderBeats();
}
function frame(t){ __draw.length = 0; drawFrame(t); return { pid: drawnPhoto(), texts: texts() }; }

/* ── ① 타임라인 길이 = (N+1) × 5초 ── */
T('길이 — 4장 25초 · 6장 35초 · 8장 45초 · 20장 105초 · 사진 없으면 25초', function(){
  eq(len3D(4), 25, '4장'); eq(len3D(6), 35, '6장');
  eq(len3D(8), 45, '8장'); eq(len3D(20), 105, '20장');
  eq(slot3DN(4), 5, '4장 슬롯 5'); eq(slot3DN(1), 2, '1장 슬롯 2(제목+①)');
  eq(photoLen(4), 20, '일반 사진 모드는 그대로 N×5');
});

T('프리셋 — 4장이면 clipEnd 25.0 · 자막 5개(제목 1 + 유형 4)', function(){
  apply3DPreset(); photos = [];
  for (let i = 0; i < 4; i++) photoId(i);
  refitPhotoLength(); sync3DCaptions(25, 4); renderBeats();
  eq(document.getElementById('clipEnd').value, '25.0', 'clipEnd');
  eq(caps().length, 5, '자막 수');
  eq(caps()[4].end, 25, '마지막 끝');
  eq(getClipRange()[1], 25, 'clip 범위');
});

/* ── ② 슬롯 매핑 (순수 함수) ── */
T('slot3DAt — 0·5초는 사진 1, 10초부터 사진 2 … 20초부터 사진 4', function(){
  const a = slot3DAt(0.5, 4, 25);  eq(a.slot, 0, '0.5s 슬롯'); eq(a.idx, 0, '0.5s 사진 1');
  const b = slot3DAt(5.5, 4, 25);  eq(b.slot, 1, '5.5s 슬롯'); eq(b.idx, 0, '5.5s 사진 1(①)');
  ok(b.local >= 5.4 && b.local <= 5.6, '사진 1은 두 슬롯을 이어서(0~10초) 쓴다: ' + b.local);
  const c = slot3DAt(10.5, 4, 25); eq(c.slot, 2, '10.5s 슬롯'); eq(c.idx, 1, '10.5s 사진 2');
  const d = slot3DAt(15.5, 4, 25); eq(d.idx, 2, '15.5s 사진 3');
  const e = slot3DAt(24.9, 4, 25); eq(e.slot, 4, '24.9s 마지막 슬롯'); eq(e.idx, 3, '24.9s 사진 4');
  const p0 = slot3DAt(2.0, 4, 25), p9 = slot3DAt(9.0, 4, 25);
  ok(p9.p > p0.p, '사진 1은 0~10초 동안 켄번스가 이어진다');
});

/* ── ③ 렌더 프레임 실측 ── */
T('렌더 — 0.5초 = 사진 1 + 제목 / 5.5초 = 사진 1 + ① / 10.5초 = 사진 2 + ②', function(){
  apply3DPreset(); fourPhotos();
  let f = frame(0.5);
  eq(f.pid, 1, '0.5s 배경 사진'); has(f.texts.join('|'), '골프카트 탈 때', '0.5s 제목');
  has(f.texts.join('|'), '꼭 있는 유형 4가지', '0.5s 유형 수');
  f = frame(5.5);
  eq(f.pid, 1, '5.5s 배경 사진 1'); has(f.texts.join('|'), '① 출발만 하려 하면', '5.5s ①');
  no(f.texts.join('|'), '꼭 있는 유형 4가지', '5.5s 에는 제목이 안 남음');
  f = frame(10.5);
  eq(f.pid, 2, '10.5s 배경 사진 2'); has(f.texts.join('|'), '② 타자마자', '10.5s ②');
  f = frame(15.5);
  eq(f.pid, 3, '15.5s 배경 사진 3'); has(f.texts.join('|'), '③ 방금 샷 망하고', '15.5s ③');
  f = frame(20.5);
  eq(f.pid, 4, '20.5s 배경 사진 4');
  ok(f.texts.join('|').indexOf('④') >= 0, '20.5s ④');
});

T('렌더 — 사진 1장이 버려지지 않는다: 5.5초에도 사진 1이 ①로 나온다', function(){
  apply3DPreset(); fourPhotos();
  const f = frame(5.5);
  eq(f.pid, 1, '사진 1');
  ok(f.texts.join('|').indexOf('①') >= 0, '① 자막');
});

T('렌더 — 댓글 유도 바는 마지막 슬롯(20~25초) 끝부분에만', function(){
  apply3DPreset(); fourPhotos();
  document.getElementById('pinnedComment').value = '여러분 동반자는 몇 번? 댓글로 알려주세요!';
  let f = frame(20.2);
  eq(findText('동반자').length, 0, '마지막 슬롯 초반에는 숨김');
  f = frame(24.5);
  eq(findText('동반자').length, 1, '마지막 슬롯 끝부분에 붙음');
  f = frame(16.0);
  eq(findText('동반자').length, 0, '중간 컷에는 안 붙음');
});

/* ── ④ 기본 자막 = 제목 1 + 유형 N ── */
T('기본 자막 — 5개, 1컷은 번호 없음, 2컷부터 ①②③④ · 5초 간격', function(){
  apply3DPreset(); photos = [];
  document.getElementById('hook1').value = '혼자 운동할 때';
  document.getElementById('hook2').value = '꼭 있는 유형 4가지 🏋️';
  const arr = default3DCaptions(25, 4);
  eq(arr.length, 5, '5컷');
  eq(arr[0].lines[0], '혼자 운동할 때', '1컷 흰 줄');
  eq(arr[0].lines[1], '꼭 있는 유형 4가지 🏋️', '1컷 노랑 줄');
  eq(arr[0].lines[0].indexOf('①'), -1, '1컷 번호 없음');
  eq(arr[1].lines[0].indexOf('①'), 0, '2컷 ①');
  eq(arr[2].lines[0].indexOf('②'), 0, '3컷 ②');
  eq(arr[3].lines[0].indexOf('③'), 0, '4컷 ③');
  eq(arr[4].lines[0].indexOf('④'), 0, '5컷 ④');
  eq(arr[1].start, 5, '2컷 5초'); eq(arr[4].start, 20, '5컷 20초'); eq(arr[4].end, 25, '끝 25초');
});

/* ── ⑤ buildPrompt3D — 컷 고정표 · 표지 규칙 · 1:1 ── */
T('4장 컷 고정표 — captions[0] 사진1 표지 · captions[1] 사진1 ① … captions[4] 사진4 ④', function(){
  const p = buildPrompt3D(25, 4);
  has(p, 'captions[0] = 0~5초 = [사진 1] 표지 → 전체 제목 훅만 (①~④ 번호 금지)', '1컷 표지');
  has(p, 'captions[1] = 5~10초 = [사진 1] → ① 유형', '2컷 ① = 사진 1');
  has(p, 'captions[2] = 10~15초 = [사진 2] → ② 유형', '3컷 ② = 사진 2');
  has(p, 'captions[3] = 15~20초 = [사진 3] → ③ 유형', '4컷 ③ = 사진 3');
  has(p, 'captions[4] = 20~25초 = [사진 4] → ④ 유형', '5컷 ④ = 사진 4');
  has(p, '[컷 고정표 — 이 표대로만 씁니다]', '고정표 헤더');
  no(p, 'captions[1] = 5~10초 = [사진 2]', '2컷이 사진 2로 밀리면 안 됨');
});

T('표지 규칙 — 번호 금지 · 사진 1 장면은 ①에서', function(){
  const p = buildPrompt3D(25, 4);
  has(p, '[1컷 = 표지] captions[0]은 [사진 1] 위에 얹는 영상 전체 제목', '표지 헤더');
  has(p, '번호를 붙이지 마세요', '번호 금지');
  has(p, '[사진 1]의 장면은 ①(captions[1])에서 설명합니다', '①로 넘김');
  has(p, '표지에 넣으면 그 순간부터 1칸씩 밀립니다', '밀림 경고');
});

T('유형 규칙 — captions[1] = ①[사진 1], captions[2] = ②[사진 2], 사진은 건너뛰지 않음', function(){
  const p = buildPrompt3D(25, 4);
  has(p, 'captions[1] = ① [사진 1], captions[2] = ② [사진 2], captions[3] = ③ [사진 3]', '번호↔사진');
  has(p, '사진을 한 장도 건너뛰지 않고 앞 사진 내용을 다음 유형에 가져오지 않습니다', '건너뛰기 금지');
  has(p, 'captions[1]에 침대 브릿지를 쓰면 오답입니다(1칸 밀림)', '오답 예시');
  has(p, '사진 k번째 = captions[k](k = 1 … 4)', '1:1');
});

T('자막 규칙 — 정확히 5개 · captions[1]~captions[4] 가 사진 1~4', function(){
  const p = buildPrompt3D(25, 4);
  has(p, 'captions는 정확히 5개(4장 + 제목 1)', '자막 개수');
  has(p, '- captions[0] (표지·1번째)', '표지 자막');
  has(p, '번호(① 등) 금지', '표지 번호 금지');
  has(p, '- captions[1]~captions[4] (사진 1~4)', '유형 자막 범위');
  has(p, '번호는 ①부터 사진 순서대로 하나씩', '번호 순서');
  has(p, '"① 출발만 하려 하면"', '유형 예시');
});

T('hook1·hook2 = captions[0] 두 줄 · clip_end 25.0 · cuts N장 1:1', function(){
  const p = buildPrompt3D(25, 4);
  has(p, '"hook1": "1컷 표지 흰 줄 — captions[0].lines[0]과 같은 문구', 'hook1');
  has(p, '"hook2": "1컷 표지 노랑 줄 — captions[0].lines[1]과 같은 문구', 'hook2');
  has(p, '"clip_end": 25.0', 'clip_end');
  has(p, '사진 4장을 1장도 버리지 않습니다', '구성');
  has(p, 'cuts[i]는 [사진 i+1] 전용', 'cuts 1:1');
  has(p, 'Pixar 3D animation style, consistent character in green cap and polo shirt', '캐릭터');
});

T('6장 · 15장 — 고정표·자막 개수·유형 수가 같이 늘어난다', function(){
  const p6 = buildPrompt3D(35, 6);
  has(p6, 'captions[6] = 30~35초 = [사진 6] → ⑥ 유형', '6장 마지막');
  has(p6, 'captions는 정확히 7개(6장 + 제목 1)', '6장 자막 7개');
  has(p6, '유형 6가지', '6가지');
  has(p6, 'captions[1]~captions[6] (사진 1~6)', '6장 범위');
  const p15 = buildPrompt3D(80, 15);
  has(p15, 'captions[15] = 75~80초 = [사진 15]', '15장 마지막');
  has(p15, 'captions는 정확히 16개(15장 + 제목 1)', '15장 자막 16개');
  has(p15, '유형 15가지', '15가지');
});

T('buildPrompt 라우팅 · 사진 없는 3D도 제목 1 + 유형 4', function(){
  document.getElementById('channel').value = '3D유형';
  document.getElementById('capStyle').value = '3d';
  applyChannel();
  const pb = buildPrompt(25, 4);
  has(pb, '사진 4장을 1장도 버리지 않습니다');
  const pv = buildPrompt(25, 0);
  has(pv, '[채널] 3D 공감·유형');
  has(pv, 'captions[0] = 0~5초 = [사진 1] 표지');
});
print('=== TEST END ===');
'''

full = stub + '\n' + src + '\n' + tests
ctx = quickjs.Context()
try:
    ctx.eval(full)
except Exception as e:
    print('EVAL ERROR:', type(e).__name__, e)
    try:
        print('\n'.join(ctx.get('__log')))
    except Exception:
        pass
    sys.exit(1)

fail_n = 0
try:
    n = ctx.eval('globalThis.__log.length')
    for i in range(n):
        line = ctx.eval(f'globalThis.__log[{i}]')
        print(line)
        if str(line).startswith('FAIL'):
            fail_n += 1
except Exception as e:
    print('log read fail', e)

# ── 마크업·소스 검사 ──
fail_markup = 0


def chk(name, cond):
    global fail_markup
    print(('PASS ' if cond else 'FAIL ') + '[markup] ' + name)
    if not cond:
        fail_markup += 1


chk('slot3DN · len3D · slot3DAt 도우미', 'function slot3DN(n)' in src and 'function len3D(n)' in src and 'function slot3DAt(t, n, len)' in src)
chk('photoFlowLen — 3D만 (N+1)×5', 'function photoFlowLen(n) { return is3D() ? len3D(n) : photoLen(n); }' in src)
chk('drawStage3D 가 slot3DAt 사용', re.search(r'function drawStage3D\(t\)[\s\S]{0,900}slot3DAt\(t, n, len\)', src) is not None)
chk('drawCommentBar3D 가 slot3DN 사용', re.search(r'function drawCommentBar3D\(t\)[\s\S]{0,600}slot3DN\(n\)', src) is not None)
chk('currentCutAspect 가 slot3DAt 사용', 'const { idx } = is3D() ? slot3DAt(t, photos.length, len) : cutIndexAt' in src)
chk('sync3DCaptions 슬롯 수 = N+1', 'const want = (cnt || CUT3D_CUTS) + 1;' in src)
chk('buildPrompt3D 슬롯 = N+1 · 유형 = N', 'const slots = n + 1;' in src and 'const types = n;' in src)
chk('AI 자막 시간을 5초 슬롯 경계로 정렬', 'captionList.length === slot3DN(photos.length)' in src)
chk('사진 라벨 [3D] k번 사진 = captions[k]', '[3D] ${idx + 1}번 사진 = captions[${idx + 1}]' in src)
chk('사진 라벨 — 1번 사진은 표지에도 나옴', '[3D] 1번 사진 = captions[1]' in src and '표지 captions[0](영상 전체 제목, 번호 금지)에도 나옴' in src)
chk('사용설명서 v3.9.21 항목', 'v3.9.21 1컷 제목 + 사진 전부 ①~N' in html)
chk('사용설명서 — 사진 1은 제목·① 두 컷', '사진 1은 <b>제목·① 두 컷(10초)</b>' in html)
chk('사용설명서 — 총 (N+1)×5초', '총 (N+1)×5초' in html)
chk('옛 문구 제거(1번 사진을 ① 유형으로 세지 않습니다)', '1번 사진을 ① 유형으로 세지 않습니다' not in html)
chk('프리셋 안내 — 사진 1은 제목·① 두 컷', '사진 1은 제목·① 두 컷(10초), 나머지는 5초씩 = (N+1)×5초' in html)
chk('index.html v3.9.21 이상', 'Park Lab AI Office v3.9.21' in index_html or ('Park Lab AI Office v3.9.22' in index_html or ('Park Lab AI Office v3.9.23' in index_html or 'Park Lab AI Office v3.9.24' in index_html)))
chk('index.html 업데이트 내역 v3.9.21', 'ai-office v3.9.21 쇼츠 3D — 1컷 제목 + 사진 1~N 전부 ①~N' in index_html)
chk('index.html 결재라인 v3.9.21', ('v3.9.21 · AI 자동 쇼츠' in index_html or ('v3.9.22 · AI 자동 쇼츠' in index_html or ('v3.9.23 · AI 자동 쇼츠' in index_html or 'v3.9.24 · AI 자동 쇼츠' in index_html))))
chk('README.md v3.9.21 섹션', '## v3.9.21 3D 공감·유형' in readme)
chk('README.md 현행 버전 표기(v3.9.21 · 피클 5계정)', ('v3.9.21 · 피클 5계정' in readme or ('v3.9.22 · 피클 5계정' in readme or ('v3.9.23 · 피클 5계정' in readme or 'v3.9.24 · 피클 5계정' in readme))))

# index.html 상단 meta 안전 — 속성값에 이스케이프 안 된 '<'·'>' 가 없어야 한다
head = index_html[:index_html.index('</head>')]
bad_meta = []
for line in head.split('\n'):
    if line.startswith('<meta ') and 'content="' in line:
        val = line.split('content="', 1)[1].rsplit('"', 1)[0]
        if '>' in val or '<' in val:
            bad_meta.append(line[:80])
    if line.startswith('<title>'):
        t = line[7:].rsplit('</title>', 1)[0]
        if '>' in t or '<' in t:
            bad_meta.append(line[:80])
chk('index.html head meta/title 에 이스케이프 안 된 <·> 없음', not bad_meta)

print(f'-- {fail_n} FAIL(JS) / {fail_markup} FAIL(markup)')
sys.exit(0 if (fail_n == 0 and fail_markup == 0) else 1)
