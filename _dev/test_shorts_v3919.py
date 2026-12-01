import re, sys
import quickjs

# v3.9.19 검증 — ① 사진↔자막 1:1 (1칸 밀림 원천 차단) ② 3D 상단 자막이 얼굴을 안 가리게 y 상단 이동
#                  ③ 영상 여러 개 = 멀티 클립 하이라이트 (구간 배분 · 타임라인 연속 · 단일 영상 회귀)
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
function near(a, b, tol, msg){ if (Math.abs(a - b) > (tol || 0.02)) throw new Error((msg || '') + ' expected ' + b + '±' + (tol||0.02) + ' got ' + a); }
function texts(){ return (__draw || []).filter(d => d.op === 'fillText').map(d => d.a); }
function strokes(){ return (__draw || []).filter(d => d.op === 'strokeText').map(d => d.a); }
function imgs(){ return (__draw || []).filter(d => d.op === 'drawImage').map(d => d.a); }
function findText(sub){ return texts().filter(t => String(t[0]).indexOf(sub) >= 0); }
function rrects(){ return (__draw || []).filter(d => d.op === 'roundRect').map(d => d.a); }

/* ── ③ 멀티 클립 도우미 ── */
function mkEl(dur, w, h){
  return { videoWidth: w || 720, videoHeight: h || 1280, readyState: 4, duration: dur,
           currentTime: 0, paused: true, muted: true,
           play(){ this.paused = false; return Promise.resolve(); }, pause(){ this.paused = true; },
           addEventListener(){}, removeEventListener(){} };
}
function mkClip(dur, start, end, name, w, h){
  const nm = name || ('clip' + (videoClips.length + 1) + '.mp4');
  return { file:{ name: nm, type:'video/mp4' }, url:'blob:' + nm, el: mkEl(dur, w, h),
           dur: dur, name: nm, start: start, end: end, thumb: '' };
}
function withClips(wins){                       // wins = [[start,end], ...] (클립 길이 10초)
  mode = 'video';
  videoFile = { name: 'clip1.mp4' };
  videoClips = wins.map((w, i) => mkClip(10, w[0], w[1], 'clip' + (i + 1) + '.mp4'));
  updateMultiUI();
  return multiTotal();
}
function resetVideo(){ videoClips = []; videoFile = null; mode = 'video'; updateMultiUI(); }

/* ── ① 사진↔자막 1:1 프롬프트 ── */
T('사진 프롬프트 — 1:1 매칭 규칙·금지 예시가 들어간다', function(){
  photos = [];
  document.getElementById('channel').value = '공통'; applyChannel();
  const p = buildPrompt(20, 4);
  has(p, '1:1 엄수', '1:1 규칙');
  has(p, '1칸 밀림 금지', '밀림 금지');
  has(p, 'captions[1](2컷)에 쓰지 마세요', '1번 사진을 2컷에 금지');
  has(p, '[사진 1]이 헬스장 거울 셀카', '헬스장 예시');
  has(p, '[사진 2]가 침대 요가 브릿지', '브릿지 예시');
  has(p, 'cuts[i]는 [사진 i+1] 전용', 'cuts 1:1');
  has(p, 'cuts는 사진 4장과 똑같은 수', 'cuts 수');
  has(p, '화면 설명은 사진에 실제로 보이는 것만', '기존 규칙 유지');
});

T('3D 프롬프트 — 사진 k = captions[k](k번 유형) · 사진 1은 제목·① 두 컷 (v3.9.21)', function(){
  photos = [];
  document.getElementById('channel').value = '3D유형';
  document.getElementById('capStyle').value = '3d';
  const p = buildPrompt(25, 4);
  has(p, '[1:1 엄수 — 1칸 밀림 금지]', '1:1 헤더');
  has(p, '사진 k번째 = captions[k](k = 1 … 4)', 'k 규칙');
  has(p, '사진 1은 제목 captions[0]과 ① captions[1] 두 컷', '사진 1 두 컷');
  has(p, '절대 앞 사진의 내용을 다음 유형 자막에 쓰지 마세요', '금지 규칙');
  has(p, 'captions[1]에 침대 브릿지를 쓰면 오답', '오답 예시');
  has(p, 'cuts[i]는 [사진 i+1] 전용', 'cuts 1:1');
  // 사진 6장이면 유형도 6가지 · 자막 7개
  const p6 = buildPrompt(35, 6);
  has(p6, 'captions[k](k = 1 … 6)', '6장 범위');
  has(p6, '유형 6가지', '유형 수');
  document.getElementById('capStyle').value = 'auto';
  document.getElementById('channel').value = '공통'; applyChannel();
});

T('사진 라벨 — [사진 k] = captions[k-1] 임을 라벨에 박는다', function(){
  has(src_marker_label(), '[사진 ${idx + 1}/${all.length}', '라벨 형식');
  has(src_marker_label(), '이 사진은 오직 ${idx + 1}번째 컷 자막·프롬프트에만 씁니다', '오직 k컷');
  has(src_marker_label(), 'captions[${idx}]', 'captions 인덱스');
});

/* ── ② 3D/상단 자막 y — 얼굴 회피 ── */
T('3D 상단 자막 — 꽉 채우기에서 12~14%(150~180px)로 올라간다', function(){
  resetVideo();
  document.getElementById('channel').value = '3D유형';
  document.getElementById('capStyle').value = '3d';
  document.getElementById('badge').value = '';
  photos = [];
  for (let i = 0; i < 4; i++) photos.push({ img:{ naturalWidth:720, naturalHeight:1280 }, dir:1, dir2:-1, url:'blob:p', video:null });
  document.getElementById('clipEnd').value = '20.0';
  document.getElementById('hook1').value = '헬스장 갈 때';
  document.getElementById('hook2').value = '꼭 있는 유형 3가지 🚩';
  document.getElementById('captionsJson').value = '[]';
  __draw.length = 0;
  drawFrame(1.0);
  const t1 = findText('헬스장 갈 때'), t2 = findText('꼭 있는 유형 3가지');
  if (!t1.length || !t2.length) throw new Error('자막 없음');
  const y1 = t1[0][2], y2 = t2[0][2];
  ok(y1 >= 0.12 * 1280 && y1 <= 0.14 * 1280, '1줄 y 12~14%: ' + y1);
  ok(y1 < 0.20 * 1280, '예전 26%(333px)보다 위: ' + y1);
  near(y2 - y1, 0.062 * 1280, 1.5, '줄 간격');
  const st = strokes().filter(s => s[0] === '헬스장 갈 때');
  ok(st.length && st[0][5] >= 8, '검은 테두리 유지');
  eq(t1[0][4], '#ffffff', '흰 줄'); eq(t2[0][4], '#FFE135', '노랑 줄');
});

T('3D 상단 자막 — 배지가 있어도 배지(56~96px)를 안 가린다', function(){
  document.getElementById('badge').value = 'GOLF · 20s';
  __draw.length = 0;
  drawFrame(1.0);
  const t1 = findText('헬스장 갈 때');
  ok(t1.length, '자막 없음');
  ok(t1[0][2] >= 104, '배지 아래에서 시작: ' + t1[0][2]);
  const bg = rrects().filter(r => r[0] === 46 && r[1] === 56);
  ok(bg.length, '배지가 그려져야 함: ' + JSON.stringify(rrects()) + ' badge=[' + document.getElementById('badge').value + '] is3D=' + is3D());
  ok(t1[0][2] > 96, '배지(56~96)와 안 겹침');
  document.getElementById('badge').value = '';
});

T('3D 상단 자막 — 원본 안 잘리게(contain)의 위 여백 배치는 그대로', function(){
  fitMode = 'contain';
  photos = [];
  for (let i = 0; i < 4; i++) photos.push({ img:{ naturalWidth:1080, naturalHeight:1080 }, dir:1, dir2:-1, url:'blob:q', video:null });
  __draw.length = 0;
  drawFrame(1.0);
  const t1 = findText('헬스장 갈 때');
  ok(t1.length, '자막 없음');
  const band = fitBands(1, BOX_FULL).top;      // 1:1 → 위 여백 280px
  ok(Math.abs(band - 280) < 1, '1:1 위 여백: ' + band);
  ok(t1[0][2] < band, '여백 안(y=' + t1[0][2] + ' < ' + band + ')');
  fitMode = 'cover';
  document.getElementById('capStyle').value = 'auto';
  document.getElementById('channel').value = '공통'; applyChannel();
  photos = [];
});

/* ── ③ 멀티 클립 하이라이트 ── */
T('클립 기본 구간 — 클립이 4초보다 길면 가운데 4초, 짧으면 전체', function(){
  const w = defaultMultiWindow(10);
  near(w.start, 3, 0.01, '10초 클립 start'); near(w.end, 7, 0.01, '10초 클립 end');
  const s = defaultMultiWindow(3);
  near(s.start, 0, 0.01, '3초 start'); near(s.end, 3, 0.01, '3초 end');
  const e = defaultMultiWindow(0.2);
  ok(e.end <= 0.2 + 1e-9, '아주 짧은 클립');
});

T('타임라인 — 구간 합계·경계·연속 재생 지점', function(){
  const total = withClips([[2,6],[0,4],[1,5]]);   // 4 + 4 + 4
  eq(total, 12, '총 길이');
  eq(getClipRange()[0], 0, '시작 0');
  eq(getClipRange()[1], 12, '끝 = 총 길이');
  ok(isMultiVideo(), '멀티 모드');
  const a = multiAt(0);
  eq(a.idx, 0, 't=0 클립'); near(a.clipT, 2, 0.001, '클립1 원본 시각');
  const b = multiAt(3.9);
  eq(b.idx, 0, 't=3.9 클립'); near(b.clipT, 5.9, 0.01, '클립1 끝 무렵');
  const c = multiAt(4);
  eq(c.idx, 1, '경계 t=4 는 클립2'); near(c.clipT, 0, 0.001, '클립2 시작');
  const d = multiAt(10);
  eq(d.idx, 2, 't=10 클립3'); near(d.clipT, 3, 0.01, '클립3 3초 지점');
  // 0.05초 간격으로 훑어 클립 번호가 뒤로 가지 않고, 각 클립 안에서 원본 시각이 증가하는지
  let prevIdx = -1, prevT = -1;
  for (let t = 0; t <= 12; t += 0.05) {
    const r = multiAt(t);
    ok(r.idx >= prevIdx, '클립 순서 역행 t=' + t);
    if (r.idx === prevIdx) ok(r.clipT >= prevT - 1e-6, '시각 역행 t=' + t);
    prevIdx = r.idx; prevT = r.clipT;
  }
  ok(multiAt(99).idx === 2, '총 길이를 넘어도 마지막 클립');
});

T('AI 구간 배분 — clips[{index,start,end}] 를 그대로 반영하고 총 길이를 다시 계산', function(){
  withClips([[2,6],[2,6],[2,6]]);          // 12초
  const r = applyMultiWindows([
    { index: 1, start: 1.2, end: 5.2 },
    { index: 2, start: 4.0, end: 8.6 },
    { index: 3, start: 0.5, end: 3.0 }
  ]);
  eq(r.applied, 3, '적용 수');
  near(r.total, 4 + 4.6 + 2.5, 0.01, '총 길이');
  near(videoClips[0].start, 1.2, 0.001, '클립1 start');
  near(videoClips[1].end, 8.6, 0.001, '클립2 end');
  const tl = r.timeline;
  near(tl[0].at, 0, 0.001, '클립1 타임라인 시작');
  near(tl[1].at, 4, 0.001, '클립2 타임라인 시작');
  near(tl[2].at, 8.6, 0.001, '클립3 타임라인 시작');
  eq(document.getElementById('clipEnd').value, '11.1', 'clipEnd 표시');
});

T('AI 구간 배분 — 범위 밖 index·깨진 구간은 무시/가운데 4초 폴백', function(){
  withClips([[2,6],[2,6]]);                 // 8초
  const r = applyMultiWindows([
    { index: 9, start: 1, end: 3 },         // 없는 클립
    { index: 2, start: 3, end: 2 },         // end < start → 폴백
    { index: 1, start: -5, end: 99 }        // 0 ~ 클립 길이로 클램프
  ]);
  eq(r.applied, 2, '적용 수(index 9 무시, index 1 은 뒤에서 처리)');
  near(videoClips[0].start, 0, 0.001, '음수 start → 0');
  ok(videoClips[0].end - videoClips[0].start <= 8.001, '클립 길이 클램프');
  const w = defaultMultiWindow(10);
  near(videoClips[1].start, w.start, 0.001, '깨진 구간 → 폴백 start');
  near(videoClips[1].end, w.end, 0.001, '깨진 구간 → 폴백 end');
  // 클립이 4개일 때도 1:1 로 배분
  withClips([[2,6],[2,6],[2,6],[2,6]]);
  const r4 = applyMultiWindows([
    { index: 1, start: 0, end: 3 }, { index: 2, start: 1, end: 4 },
    { index: 3, start: 2, end: 5 }, { index: 4, start: 3, end: 6 }
  ]);
  eq(r4.applied, 4, '4클립 전부');
  near(r4.total, 12, 0.01, '4클립 총 길이');
});

T('자막 변환 — 클립별 cues(at=구간 시작 0) → 타임라인 절대 초 · 겹침 없음', function(){
  const total = withClips([[2,6],[0,5]]);    // 4 + 5 = 9
  const r = applyMultiWindows([{ index: 1, start: 2, end: 6 }, { index: 2, start: 0, end: 5 }]);
  const tl = r.timeline;
  const caps = multiCuesToCaptions([
    { index: 1, cues: [{ at: 0, dur: 2, lines: ['헬스장 갈 때', '유형 3가지 🚩'] },
                        { at: 2.2, dur: 1.6, lines: ['거울 셀카', '폰부터 듦 📱'] }] },
    { index: 2, cues: [{ at: 0.4, dur: 2.0, lines: ['침대 브릿지', '허리 각도 👀'] }] }
  ], tl);
  eq(caps.length, 3, '자막 수');
  near(caps[0].start, 0, 0.001, '1컷 시작');
  near(caps[1].start, 2.2, 0.001, '1클립 2번째 큐');
  near(caps[2].start, 4.4, 0.001, '2클립 큐 = 4초 + 0.4');
  near(caps[2].end, 6.4, 0.001, '2클립 큐 끝');
  ok(caps[2].end <= total + 1e-6, '타임라인 밖으로 안 나감');
  for (let i = 1; i < caps.length; i++) ok(caps[i].start >= caps[i - 1].end - 1e-6, '겹침 없음');
  eq(caps[0].lines.length, 2, '2줄');
});

T('렌더 — t 가 속한 클립만 재생·시킹하고 나머지는 멈춘다', function(){
  withClips([[2,6],[1,5]]);                  // 4 + 4 = 8
  videoClips.forEach(c => { c.el.paused = false; });   // 다 재생 중인 상태에서
  __draw.length = 0;
  drawFrame(1.0);                            // 클립1 (2 + 1 = 3초)
  ok(videoClips[0].el.paused, '클립1 은 정지 상태로 시킹');
  near(videoClips[0].el.currentTime, 3, 0.05, '클립1 원본 시각');
  ok(videoClips[1].el.paused, '클립2 정지');
  eq(imgs().length, 1, '한 번만 그린다');
  __draw.length = 0;
  drawFrame(5.5);                            // 클립2 (4초 지점 → 클립2 1.5초 → 원본 2.5초)
  near(videoClips[1].el.currentTime, 2.5, 0.05, '클립2 원본 시각');
  ok(videoClips[0].el.paused, '클립1 정지');
  eq(imgs().length, 1, '한 번만 그린다(2)');
});

T('렌더 — 이어 붙인 구간을 0~총길이 전 구간 그려도 무예외', function(){
  withClips([[2,6],[0,4],[1,5]]);
  for (let t = 0; t <= 12; t += 0.25) drawFrame(t);
  drawFrame(3.999); drawFrame(4.0); drawFrame(7.999); drawFrame(8.0); drawFrame(11.999);
});

T('3D 스타일 + 클립 — 화면 전체(720×1280)에 그 클립을 채운다', function(){
  withClips([[2,6],[1,5]]);
  document.getElementById('channel').value = '3D유형';
  document.getElementById('capStyle').value = '3d';
  document.getElementById('pinnedComment').value = '몇 번?';
  document.getElementById('captionsJson').value = JSON.stringify([{ start: 0, end: 4, lines: ['훅', '유형 🚩'] }]);
  __draw.length = 0;
  drawFrame(1.0);
  const big = imgs().filter(a => a && a[2] >= 719 && a[3] >= 1279);
  ok(big.length, '풀블리드 drawImage 없음: ' + JSON.stringify(imgs()));
  const t1 = findText('훅');
  ok(t1.length && t1[0][2] <= 0.14 * 1280 + 1, '3D 자막도 상단 13%');
  document.getElementById('capStyle').value = 'auto';
  document.getElementById('channel').value = '공통'; applyChannel();
  document.getElementById('captionsJson').value = '[]';
});

T('UI — 클립 목록(순서·길이·✕)·총 길이·라벨', function(){
  const total = withClips([[2,6],[0,4.5]]);
  const box = document.getElementById('videoMultiBox');
  const list = document.getElementById('videoClips');
  eq(box.style.display, '', '패널 표시');
  has(list.innerHTML, 'clip1.mp4', '클립1 이름');
  has(list.innerHTML, 'clip2.mp4', '클립2 이름');
  has(list.innerHTML, '하이라이트 2.0~6.0s (4.0초)', '구간·길이');
  has(list.innerHTML, '타임라인 0.0~4.0s', '타임라인1');
  has(list.innerHTML, '타임라인 4.0~8.5s', '타임라인2');
  has(list.innerHTML, 'removeVideoClip(0)', '✕ 버튼');
  has(list.innerHTML, 'moveVideoClip(0,1)', '순서 버튼');
  eq(document.getElementById('clipEnd').value, '8.5', '총 길이 표시');
  eq(document.getElementById('clipEnd').readOnly, true, '멀티에서는 직접 수정 잠금');
  has(document.getElementById('videoMultiInfo').innerHTML, '클립 <b>2개</b>', '안내');
  has(document.getElementById('videoMultiInfo').innerHTML, '총 8.5초', '안내 총 길이');
  eq(document.getElementById('clipEndLabel').textContent, '총 목표 길이 (초 · 클립 하이라이트 합계)', '라벨');
  ok(beatTimes().len > 8, '비트시트 총 길이 = 타임라인');
  has(document.getElementById('beatSheet').innerHTML, '총 8.5초', '비트시트도 총 길이로 갱신');

  resetVideo();
  eq(box.style.display, 'none', '클립 없으면 패널 숨김');
  eq(document.getElementById('clipEnd').readOnly, false, '단일 모드 잠금 해제');
  eq(document.getElementById('clipEndLabel').textContent, '하이라이트 끝 (초)', '라벨 복귀');
});

T('편집 — ✕ 빼기·↑↓ 순서·총 길이 재계산', function(){
  withClips([[2,6],[0,4],[1,5]]);          // 12초
  ok(moveVideoClip(0, 1), '아래로');
  eq(videoClips[0].name, 'clip2.mp4', '순서 바뀜');
  eq(videoClips[1].name, 'clip1.mp4', '순서 바뀜2');
  ok(!moveVideoClip(0, -1), '맨 위에서 더 올릴 수 없음');
  ok(removeVideoClip(2), '클립3 빼기');
  eq(videoClips.length, 2, '2개 남음');
  near(multiTotal(), 8, 0.01, '총 길이 재계산');
  eq(document.getElementById('clipEnd').value, '8.0', '표시도 갱신');
  // 1개만 남으면 단일 영상 모드로 자동 복귀
  ok(removeVideoClip(1), '클립2 빼기');
  eq(videoClips.length, 0, '멀티 종료');
  ok(!isMultiVideo(), '단일 모드');
  ok(!!videoFile, '남은 클립은 단일 영상으로');
});

T('단일 영상 회귀 — 클립 0~1개에서는 예전 그대로', function(){
  resetVideo();
  videoFile = { name: 'one.mp4' };
  vid.duration = 20; vid.videoWidth = 1080; vid.videoHeight = 1920; vid.readyState = 4;
  document.getElementById('clipStart').value = '2';
  document.getElementById('clipEnd').value = '14';
  eq(isMultiVideo(), false, '1개는 멀티 아님');
  eq(getClipRange()[0], 2, '단일 시작');
  eq(getClipRange()[1], 14, '단일 끝');
  videoClips = [mkClip(10, 2, 6)];          // 1개만 있으면 여전히 단일
  mode = 'video';
  eq(isMultiVideo(), false, '1클립은 단일 모드');
  eq(getClipRange()[1], 14, '단일 getClipRange 유지');
  __draw.length = 0;
  drawFrame(2);
  const win = imgs().filter(a => a && a.length === 8);     // 표준 템플릿 창 = 8인자 drawImage(소스+사각형)
  eq(win.length, 1, '표준 3:2 창(720×480)에 그린다: ' + JSON.stringify(imgs()));
  resetVideo();
  vid.duration = NaN; vid.videoWidth = 0; vid.videoHeight = 0; vid.readyState = 0;
  document.getElementById('clipStart').value = '0';
  document.getElementById('clipEnd').value = '10';
});

T('AI 프롬프트 — 클립 목록·구간·cues(at=0부터)·타임라인 twist_at', function(){
  withClips([[2,6],[2,6],[2,6]]);
  const p = buildPromptMulti(videoClips, multiTotal());
  has(p, '영상 클립 3개', '클립 수');
  has(p, '클립 1: clip1.mp4 · 원본 10.0초', '클립1 목록');
  has(p, '클립 3: clip3.mp4 · 원본 10.0초', '클립3 목록');
  has(p, '"clips"', 'JSON 키');
  has(p, '"cues"', 'cues 키');
  has(p, 'index는 1부터', 'index 규칙');
  has(p, '구간 시작을 0으로 잰 초', 'at 규칙');
  has(p, '이어 붙인 타임라인', 'twist_at 규칙');
  has(p, '[클립 k · t=3.2s]', '프레임 라벨 규칙');
  has(p, '1:1 엄수', '1:1 규칙');
  has(p, '안녕하세요', '인사말 금지');
});

T('기존 기능 유지 — 함수·상수', function(){
  eq(typeof addVideoClips, 'function', 'addVideoClips');
  eq(typeof exportMultiClips, 'function', 'exportMultiClips');
  eq(typeof togglePlayMulti, 'function', 'togglePlayMulti');
  eq(typeof multiFrameParts, 'function', 'multiFrameParts');
  eq(typeof applyMultiWindows, 'function', 'applyMultiWindows');
  eq(typeof multiCuesToCaptions, 'function', 'multiCuesToCaptions');
  eq(typeof clipThumb, 'function', 'clipThumb');
  eq(typeof top3DStartY, 'function', 'top3DStartY');
  eq(typeof exportPhotos, 'function', 'exportPhotos');
  eq(typeof apply3DPreset, 'function', 'apply3DPreset');
  eq(MULTI_TARGET_MAX, 42, '상한 42초');
});
print('=== TEST END ===');
'''

# photoParts 라벨 원문(소스 문자열)을 quickjs 에 넣기 위해 넘긴다
import json
m = re.search(r"parts\.push\(\{ text: `\[사진[\s\S]{0,400}?\}\);", src)
label = m.group(0)
pre = "var __label = " + json.dumps(label) + ";\nfunction src_marker_label(){ return __label; }\n"

full = stub + '\n' + src + '\n' + pre + tests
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
index_html = open('index.html', encoding='utf-8').read()
readme = open('README.md', encoding='utf-8').read()
fail_markup = 0


def chk(name, cond):
    global fail_markup
    print(('PASS ' if cond else 'FAIL ') + '[markup] ' + name)
    if not cond:
        fail_markup += 1


chk('영상 입력 multiple', 'id="videoInput" type="file" accept="video/*" multiple' in html)
chk('멀티 클립 패널', 'id="videoMultiBox"' in html and 'id="videoClips"' in html and 'id="videoMultiInfo"' in html)
chk('숨은 영상 컨테이너', 'id="multiVideos"' in html)
chk('클립 전체 비우기', 'onclick="clearAllVideo()"' in html)
chk('클립 카드 CSS', '.clipcard' in html and '.clipbar' in html)
chk('JS isMultiVideo · getClipRange', 'function isMultiVideo()' in src and
    'if (mode === \'video\' && isMultiVideo()) return [0, Math.max(0.5, multiTotal())];' in src)
chk('JS multiAt · multiTotal · multiTimeline', 'function multiAt(t)' in src and
    'function multiTotal()' in src and 'function multiTimeline()' in src)
chk('JS addVideoClips · clipThumb · videoDurationEl', 'async function addVideoClips(files)' in src and
    'async function clipThumb(c)' in src and 'function videoDurationEl(el)' in src)
chk('JS applyMultiWindows · multiCuesToCaptions', 'function applyMultiWindows(list)' in src and
    'function multiCuesToCaptions(list, tl)' in src)
chk('JS syncMultiVideos · drawMultiVideo', 'function syncMultiVideos(t, live)' in src and
    'function drawMultiVideo(t, box)' in src)
chk('JS multiFrameParts · buildPromptMulti', 'async function multiFrameParts(st)' in src and
    'function buildPromptMulti(clips, total)' in src)
chk('JS togglePlayMulti · exportMultiClips · multiAudioStream', 'function togglePlayMulti(btn)' in src and
    'async function exportMultiClips()' in src and 'function multiAudioStream()' in src)
chk('drawFrame 가 멀티 클립을 그린다', 'drawMultiVideo(t, { x: 0, y: 300, w: 720, h: 480 });' in src)
chk('drawStage3D 가 멀티 클립을 그린다', re.search(r'function drawStage3D\(t\)[\s\S]{0,1600}isMultiVideo\(\)', src) is not None)
chk('togglePlay · exportVideo 디스패치', 'if (isMultiVideo()) return togglePlayMulti(btn);' in src and
    'if (isMultiVideo()) return exportMultiClips();' in src)
chk('beatTimes — 멀티 총 길이', 'isMultiVideo() ? multiTotal() > 0' in src)
chk('3D 자막 y = 13% (TOP3D_Y_RATIO)', 'const TOP3D_Y_RATIO = 0.13;' in src and 'function top3DStartY()' in src)
chk('3D 자막 옛 y(26%) 제거', '1280 * 0.26' not in src)
chk('contain 여백 배치 유지', 'placeTopInBand3D(lines, band)' in src)
chk('사진 프롬프트 1:1 규칙', '1칸 밀림 금지' in src and 'captions[i](i = 0 … ${photoCount - 1})' in src)
chk('3D 프롬프트 1:1 규칙', '사진 k번째 = captions[k]' in src and '오답입니다' in src)
chk('사진 라벨 captures[k-1]', 'captions[${idx}]' in src)
chk('사용설명서 v3.9.19 멀티 클립', '영상 여러 개 = 하이라이트 이어 붙이기(v3.9.19)' in html)
chk('사용설명서 v3.9.19 1:1·얼굴 회피', '사진↔자막 1:1 · 3D 자막 얼굴 회피(v3.9.19)' in html)
chk('사용설명서 3D 자막 13%', '상단 13%(≈166px' in html)
chk('index.html v3.9.19 이상', 'Park Lab AI Office v3.9.19' in index_html or 'Park Lab AI Office v3.9.20' in index_html or 'Park Lab AI Office v3.9.21' in index_html or ('Park Lab AI Office v3.9.22' in index_html or ('Park Lab AI Office v3.9.23' in index_html or 'Park Lab AI Office v3.9.24' in index_html)))
chk('index.html 업데이트 내역 v3.9.19', 'ai-office v3.9.19' in index_html)
chk('README.md v3.9.19 섹션', '## v3.9.19' in readme)
chk('README.md 현행 버전 표기', 'v3.9.19' in readme.split('\n')[2] or 'v3.9.21' in readme.split('\n')[2] or 'v3.9.22' in readme.split('\n')[2])

sys.exit(0 if (fail_n == 0 and fail_markup == 0) else 1)
