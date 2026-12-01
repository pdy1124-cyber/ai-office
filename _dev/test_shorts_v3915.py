import re, sys
import quickjs

# v3.9.15 검증 — 통영상 1개를 컷 1~N에 균등 분할해 한 번에 적용
#   ① splitRate — 컷 길이 ÷ 구간(0.5~3배속 클램프)
#   ② applySplitFromDuration(15.04s, 6컷/30초) — 6컷 전부 video.split · seg 2.5067 · offset 0/2.507/…/12.533
#   ③ 안내 문구 — "🎬 통영상 1개(15.0초)를 6컷에 2.5초씩 나눠 적용했습니다" (토스트+상태줄)
#   ④ videoTarget — offset + local × 배속, 구간 끝에서 마지막 프레임 유지
#   ⑤ syncCutVideos — 정지 상태에서 활성 컷만 offset 위치로 시킹, 나머지는 pause
#   ⑥ 공유 blob URL — 컷 하나를 되돌려도 나머지가 쓰는 URL 은 해제하지 않고, 마지막 참조가 사라질 때만 해제
#   ⑦ 분기 — 통영상 1개는 분할, 여러 개는 예전처럼 1컷부터 차례로(offset 0·split false)
#   ⑧ 개별 컷 영상(offset 0)은 종전 그대로 local % duration 반복
#   ⑨ primeCutVideos — 저장·미리보기 전에 각 컷을 자기 offset 으로 이동
#   ⑩ 마크업·버전 — 버튼·사용설명서 v3.9.15 · index.html·README.md v3.9.15
html_path = sys.argv[1] if len(sys.argv) > 1 else 'shorts.html'
html = open(html_path, encoding='utf-8').read()
scripts = re.findall(r'<script[^>]*>(.*?)</script>', html, re.S)
assert len(scripts) == 1, len(scripts)
src = scripts[0]

stub = re.search(r"stub = r'''(.*?)'''", open('_dev/test_shorts_3d.py', encoding='utf-8').read(), re.S).group(1)

prelude = r'''
/* ── 계측용 (v3.9.15): blob URL 해제 기록 · Gemini 요청 본문 기록 ── */
globalThis.__revoked = [];
URL.revokeObjectURL = function(u){ __revoked.push(String(u)); };
globalThis.__calls = [];
globalThis.__bodies = [];
globalThis.__plan = [];
globalThis.fetch = function(url, opts){
  __calls.push(String(url));
  __bodies.push(opts && opts.body ? String(opts.body) : '');
  const p = __plan.length ? __plan.shift() : { net: true };
  if (p.net) return Promise.reject(new TypeError('Failed to fetch'));
  if (p.status) {
    return Promise.resolve({ ok:false, status:p.status, statusText:'ERR', text: function(){
      return Promise.resolve(JSON.stringify({ error:{ code:p.status, message: p.msg || 'boom' } }));
    } });
  }
  const text = typeof p.text === 'string' ? p.text : JSON.stringify(p.body);
  return Promise.resolve({ ok:true, status:200, statusText:'OK', text: function(){ return Promise.resolve(text); } });
};
function planOk(obj){ return { body:{ candidates:[{ content:{ parts:[{ text: typeof obj === 'string' ? obj : JSON.stringify(obj) }] } }] } }; }
'''

tests = r'''
function eq(a, b, msg){ if (a !== b) throw new Error((msg || '') + ' expected ' + b + ' got ' + a + ' :: ' + JSON.stringify(a)); }
function near(a, b, tol, msg){ if (Math.abs(a - b) > (tol == null ? 1e-6 : tol)) throw new Error((msg || '') + ' expected ' + b + ' got ' + a); }
function has(s, k, msg){ if (String(s).indexOf(k) < 0) throw new Error((msg || '누락') + ': ' + k + ' ← in: ' + String(s).substr(0, 400)); }
function no(s, k, msg){ if (String(s).indexOf(k) >= 0) throw new Error((msg || '있으면 안 됨') + ': ' + k); }
async function run(name, fn){
  try { await fn(); print('PASS ' + name); }
  catch(e){ print('FAIL ' + name + ' :: ' + (e && e.message || e)); }
}
function mkPhotos(n){
  photos = []; mode = 'photo';
  document.getElementById('clipStart').value = '0';
  document.getElementById('clipEnd').value = String(n * 5);
  for (let i = 0; i < n; i++) {
    photos.push({ img:{ naturalWidth:900, naturalHeight:1200 }, dir: i % 2 ? -1 : 1, dir2: i % 3 === 2 ? 1 : -1,
                  url:'blob:p' + i, promptEn:'P' + (i + 1), video:null });
  }
}
function statusText(){ return document.getElementById('aiStatus').__realText || document.getElementById('aiStatus').textContent; }
function toastText(){ return document.getElementById('toast').textContent; }
function imgs(){ return (__draw || []).filter(d => d.op === 'drawImage').map(d => d.a); }

(async function(){
  await run('① splitRate — 컷 길이 ÷ 구간, 0.5~3배속', async function(){
    near(splitRate(5, 15.04 / 6), 0.501, 1e-9, '30초/6컷 · 2.5067초 구간 = 0.501배속');
    eq(splitRate(1, 5), 3, '구간이 길면 빠르게 — 상한 3배속');
    eq(splitRate(100, 1), 0.5, '구간이 짧으면 느리게 — 하한 0.5배속');
    eq(splitRate(2.5, 2.5), 1, '같은 길이면 1배속');
  });

  await run('② applySplitFromDuration — 15.04초 → 6컷에 2.5067초씩 offset 분배', async function(){
    mkPhotos(6);
    const msg = applySplitFromDuration(15.04, { name:'68307-full.mp4' }, 'blob:full');
    eq(photos.length, 6, '컷 수');
    photos.forEach((p, i) => {
      if (!p.video || !p.video.el) throw new Error('컷 ' + (i + 1) + ' 영상 없음');
      eq(p.video.split, true, '컷 ' + (i + 1) + ' split');
      near(p.video.seg, 15.04 / 6, 1e-9, '컷 ' + (i + 1) + ' seg');
      eq(p.video.url, 'blob:full', '컷 ' + (i + 1) + ' 공유 URL');
      eq(p.video.name, '68307-full.mp4', '이름');
    });
    near(photos[0].video.offset, 0, 1e-9, '1컷 offset');
    near(photos[1].video.offset, 2.507, 1e-9, '2컷 offset');
    near(photos[2].video.offset, 5.013, 1e-9, '3컷 offset');
    near(photos[3].video.offset, 7.52, 1e-9, '4컷 offset');
    near(photos[4].video.offset, 10.027, 1e-9, '5컷 offset');
    near(photos[5].video.offset, 12.533, 1e-9, '6컷 offset');
    near(photos[5].video.offset + photos[5].video.seg, 15.04, 0.01, '마지막 컷 끝 = 영상 끝');
    near(photos[0].video.rate, 0.501, 1e-9, '배속(2.5067초 구간 ÷ 5초 컷)');
    eq(msg, '🎬 통영상 1개(15.0초)를 6컷에 2.5초씩 나눠 적용했습니다', '반환 문구');
    has(statusText(), '🎬 통영상 1개(15.0초)를 6컷에 2.5초씩 나눠 적용했습니다', '상태줄');
    has(statusText(), '0.5배속', '상태줄 배속 안내');
    has(toastText(), '🎬 통영상 1개(15.0초)를 6컷에 2.5초씩 나눠 적용했습니다', '토스트');
    has(statusText(), '1컷 0~2.5초', '상태줄 구간 안내');
    has(statusText(), '6컷 12.5~15.0초', '상태줄 마지막 구간');
    const h = document.getElementById('photoCuts').innerHTML;
    eq((h.match(/MP4/g) || []).length, 6, 'MP4 배지 6개');
    eq((h.match(/✂/g) || []).length, 6, '✂ 구간 표시 6개');
    has(h, '✂ 0.0~2.5s', '1컷 구간');
    has(h, '✂ 12.5~15.0s', '6컷 구간');
    has(document.getElementById('photoInfo').textContent, '🎬 통영상 분할 6컷', '사진 정보');
  });

  await run('③ videoTarget — offset + local × 배속, 구간 끝에서 마지막 프레임 유지', async function(){
    const item = photos[2];
    const v = item.video.el;
    v.duration = 15.04;
    near(videoTarget(v, item, 0), 5.013, 1e-9, '구간 시작');
    near(videoTarget(v, item, 1), 5.013 + 0.501, 1e-3, '1초 재생 = 0.501초 이동(절반 속도)');
    near(videoTarget(v, item, 5), 5.013 + 2.5067 - 0.04, 1e-3, '컷 길이(5초)에서 구간 끝 = 마지막 프레임');
    near(videoTarget(v, item, 99), 5.013 + 2.5067 - 0.04, 1e-3, '구간 끝에서 마지막 프레임 유지');
  });

  await run('④ syncCutVideos — 정지 상태에서 활성 컷만 offset 으로 시킹, 나머지는 멈춤', async function(){
    playing = false; recording = false;
    photos.forEach(p => { p.video.el.currentTime = 99; p.video.el.paused = false; });
    syncCutVideos(1, 0);
    near(photos[1].video.el.currentTime, 2.507, 1e-9, '2컷 → 자기 offset');
    eq(photos[0].video.el.paused, true, '1컷 정지');
    eq(photos[1].video.el.paused, true, '2컷 정지(미리보기 아닐 때)');
    syncCutVideos(3, 0.5);
    near(photos[3].video.el.currentTime, 7.52 + 0.5 * 0.501, 1e-3, '4컷 진행');
  });

  await run('⑤ 공유 URL — 한 컷을 되돌려도 나머지는 유지, 마지막 참조가 사라질 때만 해제', async function(){
    __revoked.length = 0;
    revertCutVideo(0);
    eq(photos[0].video, null, '1컷 사진으로');
    eq(photos.filter(p => p.video).length, 5, '나머지 5컷 유지');
    eq(__revoked.length, 0, '아직 쓰는 컷이 있어 해제 안 함');
    for (let i = 0; i < photos.length; i++) if (photos[i].video) revertCutVideo(i);
    eq(photos.filter(p => p.video).length, 0, '전부 되돌림');
    eq(__revoked.filter(u => u === 'blob:full').length, 1, '마지막 참조에서 한 번 해제');
  });

  await run('⑥ 분기 — 파일 1개는 통영상 분할, 여러 개는 1컷부터 차례로', async function(){
    mkPhotos(6);
    let called = null;
    const orig = splitVideoAcrossCuts;
    splitVideoAcrossCuts = function(f){ called = f && f.name; return 'split'; };
    batchReplaceVideos([{ type:'video/mp4', name:'full.mp4' }], 0);
    eq(called, 'full.mp4', '1개 → 분할 경로');
    eq(photos[0].video, null, '1개일 때 컷 1만 바꾸지 않음');
    splitVideoAcrossCuts = orig;

    batchReplaceVideos([{ type:'video/mp4', name:'c1.mp4' }, { type:'video/mp4', name:'c2.mp4' }, { type:'video/mp4', name:'c3.mp4' }], 0);
    [0, 1, 2].forEach(i => {
      if (!photos[i].video) throw new Error('컷 ' + (i + 1) + ' 개별 영상 없음');
      eq(photos[i].video.split, false, '컷 ' + (i + 1) + ' 개별');
      eq(photos[i].video.offset, 0, '컷 ' + (i + 1) + ' offset 0');
      eq(photos[i].video.rate, 1, '컷 ' + (i + 1) + ' 1배속');
    });
    eq(photos[3].video, null, '4컷은 사진 그대로');
  });

  await run('⑦ 1컷뿐이면 분할 없이 그대로 교체', async function(){
    mkPhotos(1);
    splitVideoAcrossCuts({ type:'video/mp4', name:'one.mp4' });
    if (!photos[0].video) throw new Error('1컷 영상 없음');
    eq(photos[0].video.split, false, 'split 아님');
    eq(photos[0].video.offset, 0, 'offset 0');
  });

  await run('⑧ 개별 컷 영상(offset 0)은 종전처럼 local % duration 반복', async function(){
    mkPhotos(3);
    replaceCutVideo(1, { type:'video/mp4', name:'cut2.mp4' });
    const item = photos[1], v = item.video.el;
    v.duration = 4;
    near(videoTarget(v, item, 5), 1, 1e-9, '5초 → 1초');
    near(videoTarget(v, item, 4), 0, 1e-9, '4초 → 0초');
  });

  await run('⑨ primeCutVideos — 각 컷을 자기 offset 으로 옮긴다', async function(){
    mkPhotos(6);
    applySplitFromDuration(15.04, { name:'full.mp4' }, 'blob:full2');
    photos.forEach(p => { p.video.el.currentTime = 0; });
    primeCutVideos();
    near(photos[0].video.el.currentTime, 0, 1e-9, '1컷');
    near(photos[2].video.el.currentTime, 5.013, 1e-9, '3컷');
    near(photos[5].video.el.currentTime, 12.533, 1e-9, '6컷');
  });

  await run('⑩ 분할 후 렌더 — 전 구간 무예외 + 영상 프레임이 그려진다', async function(){
    photos.forEach(p => { if (p.video) { p.video.el.readyState = 3; p.video.el.videoWidth = 640; p.video.el.videoHeight = 360; } });
    __draw.length = 0;
    for (let t = 0; t <= 15.04; t += 0.25) drawFrame(t);
    if (!imgs().length) throw new Error('drawImage 없음');
    document.getElementById('channel').value = '3D유형';
    document.getElementById('capStyle').value = '3d';
    document.getElementById('clipEnd').value = '15.04';
    for (let t = 0; t <= 15.0; t += 0.5) drawFrame(t);
    document.getElementById('channel').value = '공통';
    document.getElementById('capStyle').value = 'std';
  });

  await run('⑩-2 썸네일도 컷 시작 지점(#t=)을 가리킨다', async function(){
    mkPhotos(3);
    applySplitFromDuration(15.04, { name:'full.mp4' }, 'blob:thumb');
    eq(videoThumbSrc(photos[0]), 'blob:thumb', '1컷은 0초(프래그먼트 없음)');
    eq(videoThumbSrc(photos[2]), 'blob:thumb#t=10.03', '3컷은 #t=10.03');
    const h = document.getElementById('photoThumbs').innerHTML;
    has(h, 'blob:thumb#t=10.03', '썸네일 video src 프래그먼트');
    replaceCutVideo(0, { type:'video/mp4', name:'one.mp4' });
    no(videoThumbSrc(photos[0]), '#t=', '개별 컷 영상은 프래그먼트 없음');
  });

  await run('⑪ 2차 프롬프트 — 1차 훅·반전·자막을 컨텍스트로 넣고 cuts 는 금지', async function(){
    mkPhotos(6);
    applySplitFromDuration(15.04, { name:'full.mp4' }, 'blob:full3');
    document.getElementById('channel').value = '골프랩';
    document.getElementById('badge').value = 'GRIP CHECK';
    document.getElementById('hook1').value = '그립, 그렇게 [잡으면]';
    document.getElementById('hook2').value = '공이 [오른쪽]으로 갑니다';
    document.getElementById('twist').value = '그런데';
    document.getElementById('twistLine').value = '두 손 V자를 같은 방향으로';
    document.getElementById('twistAt').value = '8.3';
    document.getElementById('closing').value = '오른쪽 미스는 그립입니다';
    document.getElementById('pinnedComment').value = '지금 그립, V자는 어디를 보고 있나요?';
    document.getElementById('captionsJson').value = JSON.stringify([
      { start:0, end:5, lines:['그립, 그렇게 잡으면','공이 오른쪽으로 갑니다'] },
      { start:5, end:10, lines:['다들 V자를','반대로 맞춥니다'] }
    ]);
    const p = buildRetimePrompt(0, 30, 8);
    has(p, '그립, 그렇게 [잡으면]', '1차 훅1 컨텍스트');
    has(p, '공이 [오른쪽]으로 갑니다', '1차 훅2 컨텍스트');
    has(p, 'GRIP CHECK', '1차 배지 컨텍스트');
    has(p, '그런데', '1차 반전 컨텍스트');
    has(p, '다들 V자를', '1차 자막 컨텍스트');
    has(p, '영상으로 교체된 컷 6개', '교체 컷 수');
    has(p, '통영상 1개를 컷 수만큼 균등 분할', '통영상 분할 안내');
    has(p, 't="', '프레임 타임스탬프 기준');
    has(p, 'cuts·prompt_en(Flow 프롬프트)은 만들지 마세요', 'cuts 금지');
    has(p, '0.0~30.0초', '타임라인 범위');
  });

  await run('⑫ applyRetime — 자막·훅·반전만 바꾸고 Flow 프롬프트는 그대로', async function(){
    const before = photos.map(p => p.promptEn);
    document.getElementById('hook1').value = 'OLD';
    document.getElementById('hookForm').value = '자동';
    const ok = applyRetime({
      badge:'NEW BADGE', hook_type:'수치형', hook1:'3초면 [끝]', hook2:'그립 하나로 갈립니다',
      twist_at:9.2, twist:'하지만', twist_line:'V자를 같은 방향으로', speaker:'골프 스윙', source:'출처 · 테스트',
      closing:'오른쪽 미스는 그립', pinned_comment:'V자는 어디를 보고 있나요?',
      captions:[{ start:-3, end:40, lines:['1컷 장면','실제 화면 기준'] },{ start:6, end:9, lines:['2컷 장면','바뀐 타이밍'] }],
      cuts:[{ prompt_en:'SHOULD NOT APPLY' }]
    }, 0, 30);
    eq(ok, true, '반영 성공');
    eq(document.getElementById('hook1').value, '3초면 [끝]', '훅1');
    eq(document.getElementById('hookForm').value, '수치형', '훅 문형(자동일 때)');
    eq(document.getElementById('twistAt').value, '9.2', '반전 시점 = 절대초 - 시작');
    eq(document.getElementById('twist').value, '하지만', '반전 한마디');
    const caps = JSON.parse(document.getElementById('captionsJson').value);
    eq(caps.length, 2, '자막 2개');
    eq(caps[0].start, 0, '시작 하한 클램프');
    eq(caps[0].end, 30, '끝 상한 클램프');
    eq(caps[1].lines[0], '2컷 장면', '문구');
    eq(photos.map(p => p.promptEn).join('|'), before.join('|'), 'Flow 프롬프트 불변');
  });

  await run('⑬ reanalyzeWithVideos — 실제 영상 프레임으로 2차 분석 후 토스트·2번 탭', async function(){
    mkPhotos(6);
    document.getElementById('clipEnd').value = '30';
    applySplitFromDuration(15.04, { name:'full.mp4' }, 'blob:full4');
    document.getElementById('hook1').value = '원래 훅';
    document.getElementById('captionsJson').value = JSON.stringify([{ start:0, end:5, lines:['원래 자막','그대로 둘 것'] }]);
    const prompts = photos.map(p => p.promptEn);
    localStorage.setItem('pickle_gemini_api_key', 'KEY');
    const origParts = timelineFrameParts;
    timelineFrameParts = async function(){ return { parts:[{ text:'[t=0.0s · 컷 1]' }, { inline_data:{ mime_type:'image/jpeg', data:'AAAA' } }], K:6, videoFrames:6 }; };
    __plan = [ planOk({
      badge:'', hook_type:'질문형', hook1:'장면에 맞춘 [훅]', hook2:'실제 영상 기준입니다',
      twist_at:12.5, twist:'그런데', twist_line:'장면이 바뀌는 지점', speaker:'테스트', source:'출처',
      closing:'장면에 맞춰 닫습니다', pinned_comment:'어느 장면이 기억나나요?',
      captions:[{ start:0, end:4, lines:['첫 장면','실제 영상'] },{ start:4, end:8, lines:['둘째 장면','타이밍 맞춤'] }]
    }) ];
    document.getElementById('toast').textContent = '';
    await reanalyzeWithVideos();
    timelineFrameParts = origParts;
    eq(__calls.length, 1, 'Gemini 호출 1회');
    has(__bodies[0], '원래 훅', '1차 훅을 컨텍스트로 전송');
    has(__bodies[0], '원래 자막', '1차 자막을 컨텍스트로 전송');
    eq(document.getElementById('hook1').value, '장면에 맞춘 [훅]', '훅 갱신');
    const caps = JSON.parse(document.getElementById('captionsJson').value);
    eq(caps[1].start, 4, '자막 갱신');
    eq(document.getElementById('twistAt').value, '12.5', '반전 시점');
    has(toastText(), '✅ 영상 장면에 맞춰 자막·훅을 다시 맞췄습니다!', '완료 토스트');
    has(statusText(), '영상 장면에 맞춰 자막·훅을 다시 맞췄습니다', '상태줄');
    has(statusText(), '자막 2개', '자막 개수 안내');
    eq(photos.map(p => p.promptEn).join('|'), prompts.join('|'), 'Flow 프롬프트 불변');
    eq(reanalyzing, false, '버튼 복구');
  });

  await run('⑭ 영상이 없으면 2차 분석은 안내만 (Gemini 호출 0회)', async function(){
    mkPhotos(3);
    localStorage.setItem('pickle_gemini_api_key', 'KEY');
    __calls.length = 0;
    document.getElementById('toast').textContent = '';
    await reanalyzeWithVideos();
    eq(__calls.length, 0, '호출 없음');
    has(toastText(), '먼저 Flow에서 받은 MP4를 넣어 주세요', '안내 토스트');
  });

  print('=== TEST END ===');
  globalThis.__done = true;
})();
'''

ctx = quickjs.Context()
try:
    ctx.eval(stub + '\n' + prelude + '\n' + src + '\n' + tests)
except Exception as e:
    print('EVAL ERROR:', type(e).__name__, e)
    try:
        print('\n'.join(ctx.get('__log')))
    except Exception:
        pass
    sys.exit(1)

jobs = 0
while jobs < 200000:
    try:
        if not ctx.execute_pending_job():
            break
    except Exception as e:
        print('JOB ERROR:', e)
        break
    jobs += 1

n = ctx.eval('globalThis.__log.length')
log = [ctx.eval(f'globalThis.__log[{i}]') for i in range(n)]
log = [x for x in log if x]
for line in log:
    print(line)
pass_n = sum(1 for l in log if l.startswith('PASS'))
fail_n = [l for l in log if l.startswith('FAIL')]
finished = bool(ctx.get('__done'))
print(f'-- {pass_n} PASS / {len(fail_n)} FAIL / async {"END" if finished else "MISSING"}')

# ── 소스·문서 검사 ──
index_html = open('index.html', encoding='utf-8').read()
readme = open('README.md', encoding='utf-8').read()
checks = [
    ('shorts.html 분할 버튼', '🎬 통영상 1개로 전 컷 채우기' in html and 'id="splitVideoInput"' in html),
    ('shorts.html onSplitVideoPick 연결', 'onchange="onSplitVideoPick(this)"' in html),
    ('shorts.html applySplitFromDuration', 'function applySplitFromDuration(' in src),
    ('shorts.html videoTarget = offset + local', 'function videoTarget(' in src and 'local * rate' in src),
    ('shorts.html batchReplaceVideos 1개 분기', 'files.length === 1 && photos.length >= 2' in src),
    ('shorts.html freeVideoUrl 공유 보호', 'function freeVideoUrl(' in src),
    ('shorts.html primeCutVideos', 'function primeCutVideos(' in src and 'await primeCutVideos()' in src),
    ('shorts.html 안내 문구', '통영상 1개(${dur.toFixed(1)}초)를 ${n}컷에 ${seg.toFixed(1)}초씩 나눠 적용했습니다' in src),
    ('shorts.html 사용설명서 v3.9.15', '<b>🎬 통영상 1개로 전 컷 채우기(v3.9.15)</b>' in html),
    ('shorts.html 재분석 버튼', 'id="retimeBtn"' in html and 'onclick="reanalyzeWithVideos()"' in html),
    ('shorts.html 2차 프롬프트 cuts 금지', 'cuts·prompt_en(Flow 프롬프트)은 만들지 마세요' in src),
    ('shorts.html 2차 프롬프트 1차 컨텍스트', '1차 결과 — 이 의도와 주제는 유지' in src and '기존 자막 — 문구는 살리고' in src),
    ('shorts.html 2차 완료 문구', '영상 장면에 맞춰 자막·훅을 다시 맞췄습니다!' in src),
    ('shorts.html 타임라인 프레임 추출', 'async function timelineFrameParts(' in src and '[t=${t.toFixed(1)}s' in src),
    ('shorts.html 사용설명서 영상 재분석', '영상에 맞춰 자막·훅 다시 따기(v3.9.15)' in html),
    ('shorts.html 점선 영역 1개 안내', '1개만 떨어뜨리면' in html),
    ('API 키 바로가기 — 발급', 'href="https://aistudio.google.com/apikey" target="_blank" rel="noopener"' in html),
    ('API 키 바로가기 — 사용량·한도', 'href="https://aistudio.google.com/usage" target="_blank" rel="noopener"' in html),
    ('API 키 바로가기 — 모달 안 2칸', 'class="keylinks"' in html and '📊 무료 사용량·한도 보기' in html),
    ('API 키 바로가기 — 사용설명서 병기', 'aistudio.google.com/apikey' in html and 'aistudio.google.com/usage' in html),
    ('index.html v3.9.15 이상', ('Park Lab AI Office v3.9.15' in index_html) or ('Park Lab AI Office v3.9.16' in index_html) or ('Park Lab AI Office v3.9.17' in index_html) or ('Park Lab AI Office v3.9.18' in index_html) or ('Park Lab AI Office v3.9.19' in index_html) or ('Park Lab AI Office v3.9.20' in index_html) or ('Park Lab AI Office v3.9.21' in index_html or ('Park Lab AI Office v3.9.22' in index_html or ('Park Lab AI Office v3.9.23' in index_html or 'Park Lab AI Office v3.9.24' in index_html))) or (('Park Lab AI Office v3.9.22' in index_html or ('Park Lab AI Office v3.9.23' in index_html or 'Park Lab AI Office v3.9.24' in index_html)))),
    ('index.html 업데이트 내역 v3.9.15', 'ai-office v3.9.15 쇼츠 통영상 1개로 전 컷 자동 분할' in index_html),
    ('index.html 통영상 문구', '통영상 1개로 전 컷 자동 분할' in index_html),
    ('README.md v3.9.15 섹션', '## v3.9.15 통영상 1개로 전 컷 자동 분할' in readme),
    ('README.md 현행 버전 표기', ('v3.9.15' in readme.split('\n')[2]) or ('v3.9.16' in readme.split('\n')[2]) or ('v3.9.17' in readme.split('\n')[2]) or (('v3.9.21' in readme.split('\n')[2]) or ('v3.9.22' in readme.split('\n')[2]))),
]
markup_fail = 0
for name, ok in checks:
    print(('PASS ' if ok else 'FAIL ') + '[markup] ' + name)
    if not ok:
        markup_fail += 1

sys.exit(0 if (not fail_n and markup_fail == 0 and finished) else 1)
