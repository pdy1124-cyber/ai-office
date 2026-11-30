import re, sys
import quickjs

# v3.9.10 검증 — ① Gemini 120초 타임아웃 + AbortError 자동 폴백 ② 분석 완료 시 2번 탭 자동 전환
# ③ Flow 공식 주소(https://flow.google.com/) + 공식 UI 순서 안내
# DOM·캔버스 스텁은 test_shorts_3d.py 것을 재사용하고, 여기서 fetch·탭 추적을 덧붙인다.
html_path = sys.argv[1] if len(sys.argv) > 1 else 'shorts.html'
html = open(html_path, encoding='utf-8').read()
scripts = re.findall(r'<script[^>]*>(.*?)</script>', html, re.S)
assert len(scripts) == 1, len(scripts)
src = scripts[0]

stub = re.search(r"stub = r'''(.*?)'''", open('_dev/test_shorts_3d.py', encoding='utf-8').read(), re.S).group(1)

prelude = r'''
globalThis.document.body = { appendChild(){}, removeChild(){} };
function track(){ const o = { on:false }; o.classList = { add(){ o.on = true; }, remove(){ o.on = false; } }; return o; }
globalThis.__tabs = [track(), track(), track()];
globalThis.__panels = [track(), track(), track()];
globalThis.__els['p0'] = __panels[0];
globalThis.__els['p1'] = __panels[1];
globalThis.document.querySelectorAll = function(sel){
  if (sel === '.tab') return __tabs;
  if (sel === '.panel') return __panels;
  return [];
};
globalThis.__calls = [];
globalThis.fetch = function(url, opt){
  __calls.push(String(url));
  return globalThis.__fetchImpl(String(url), opt);
};
'''

tests = r'''
function T(name, fn){ try { fn(); print('PASS ' + name); } catch(e){ print('FAIL ' + name + ' :: ' + (e && e.message || e)); } }
function eq(a, b, msg){ if (a !== b) throw new Error((msg || '') + ' expected ' + b + ' got ' + a); }
function has(s, k, msg){ if (String(s).indexOf(k) < 0) throw new Error((msg || '누락') + ': ' + k); }
function no(s, k, msg){ if (String(s).indexOf(k) >= 0) throw new Error((msg || '있으면 안 됨') + ': ' + k); }
async function run(name, fn){
  try { await fn(); print('PASS ' + name); }
  catch(e){ print('FAIL ' + name + ' :: ' + (e && e.message || e)); }
}
function okResp(obj){
  return { ok:true, status:200, statusText:'OK', text: function(){
    return Promise.resolve(JSON.stringify({ candidates:[{ content:{ parts:[{ text: JSON.stringify(obj) }] } }] }));
  } };
}
function abortErr(){ const e = new Error('The user aborted a request.'); e.name = 'AbortError'; return e; }
function errResp(code, msg){
  return { ok:false, status:code, statusText:'ERR', text: function(){
    return Promise.resolve(JSON.stringify({ error:{ code: code, message: msg } }));
  } };
}

T('v3.9.10 상수 — 120초 타임아웃 · Flow 공식 주소', function(){
  eq(API_TIMEOUT_MS, 120000, '생성 호출 1회 타임아웃');
  eq(TEST_TIMEOUT_MS, 20000, '키 테스트는 20초 유지');
  eq(AI_TOTAL_BUDGET_MS, 240000, '전체 상한 4분');
  eq(FLOW_URL, 'https://flow.google.com/', 'Flow 공식 주소');
  eq(FLOW_STEPS, '모델명 클릭 → Video → Video Frames → + Add start frame에 사진 넣고 → Ctrl+V 붙여넣기', '공식 UI 순서 문구');
  has(FLOW_NOTE, 'Nano Banana Pro', '기본 이미지 모드 안내');
});

globalThis.__done = false;
(async function(){
  await run('타임아웃(AbortError) → 같은 모델 재시도 없이 다음 폴백 모델로 자동 전환', async function(){
    __calls = [];
    let n = 0;
    globalThis.__fetchImpl = function(){
      n++;
      if (n === 1) return Promise.reject(abortErr());
      return Promise.resolve(okResp({ ok: 1 }));
    };
    const st = __mk('aiStatus'); st.textContent = '';
    const got = await requestGeminiSmart('KEY', [{ text: 'x' }], { timeoutMs: 60000, json: true, status: st });
    eq(got.model, MODEL_CHAIN[1], '두 번째 모델로 폴백');
    eq(__calls.length, 2, '타임아웃은 즉시 폴백(같은 모델 재시도 없음)');
    has(st.textContent, '자동 전환', '상태줄 폴백 안내');
  });

  await run('모든 모델 타임아웃 → 에러로 끊지 않고 3개 모델 모두 시도 후 안내', async function(){
    __calls = [];
    globalThis.__fetchImpl = function(){ return Promise.reject(abortErr()); };
    const st = __mk('aiStatus'); st.textContent = '';
    let err = null;
    try { await requestGeminiSmart('KEY', [{ text: 'x' }], { timeoutMs: 120000, json: true, status: st }); }
    catch(e){ err = e; }
    if (!err) throw new Error('타임아웃인데 예외 없이 끝남');
    eq(err.kind, 'timeout', 'timeout 종류');
    has(err.message, '모두 응답이 제때', '전체 실패 안내');
    has(err.message, '120초', '1회 상한 표기');
    eq(__calls.length, MODEL_CHAIN.length, '폴백 모델 전부 시도');
    has(st.textContent, '응답이 제때', '상태줄 전체 실패 안내');
  });

  await run('타임아웃 폴백 2단계 — 2번째 모델이 응답하면 그 모델로 성공', async function(){
    __calls = [];
    let n = 0;
    globalThis.__fetchImpl = function(){
      n++;
      if (n <= 2) return Promise.reject(abortErr());
      return Promise.resolve(okResp({ ok: 2 }));
    };
    const got = await requestGeminiSmart('KEY', [{ text: 'x' }], { timeoutMs: 60000, json: true, status: __mk('aiStatus') });
    eq(got.model, MODEL_CHAIN[2], '3번째 모델');
    eq(__calls.length, 3, '모델마다 1회');
  });

  await run('401(키 오류)은 폴백 없이 즉시 안내 (기존 동작 유지)', async function(){
    __calls = [];
    globalThis.__fetchImpl = function(){ return Promise.resolve(errResp(401, 'API key not valid')); };
    let err = null;
    try { await requestGeminiSmart('KEY', [{ text: 'x' }], { timeoutMs: 120000, json: true }); }
    catch(e){ err = e; }
    eq(err && err.status, 401, '401 그대로');
    eq(__calls.length, 1, '재시도·폴백 없음');
  });

  await run('503 혼잡은 기존 재시도 경로 유지 — 타임아웃 폴백과 섭이지 않는다', async function(){
    // sleep(1.5s)은 setTimeout을 쓰기 때문에 대기 타이머는 즉시 반환시키고 재시도 진입만 확인한다
    const real = globalThis.setTimeout;
    globalThis.setTimeout = function(){ return 1; };
    try {
      const st = __mk('aiStatus'); st.textContent = '';
      globalThis.__calls = [];
      globalThis.__fetchImpl = function(){ return Promise.resolve(errResp(503, 'high demand')); };
      const p = requestGeminiSmart('KEY', [{ text: 'x' }], { timeoutMs: 120000, json: true, status: st });
      for (let i = 0; i < 12; i++) await Promise.resolve();
      p.catch(function(){});
      has(st.textContent, '혼잡', '상태줄 혼잡 재시도 안내');
      has(st.textContent, '재시도', '재시도 문구');
    } finally { globalThis.setTimeout = real; }
  });

  // v3.9.12: 사진 모드는 2번 탭으로 튕기지 않고 1번 탭 안 STEP 2로 스크롤 / 영상 모드는 기존 자동 탭 전환 유지
  await run('AI 분석 완료(사진 모드) → 2번 탭으로 튕기지 않고 1번 탭에서 STEP 2로 스크롤 + 완료 토스트', async function(){
    mode = 'photo';
    aiAnalyzed = false;
    photos = [];
    photos.push({ img:{ naturalWidth:900, naturalHeight:1200 }, dir:1, dir2:-1, url:'blob:1', promptEn:'p', video:null });
    localStorage.setItem('pickle_gemini_api_key', 'KEY');
    __tabs.forEach(t => t.on = false);
    __panels.forEach(p => p.on = false);
    __calls = [];
    globalThis.__scrolled = [];
    document.getElementById('photoFlowArea').scrollIntoView = function(o){ globalThis.__scrolled.push(['photoFlowArea', o && o.behavior]); };
    globalThis.__fetchImpl = function(){
      return Promise.resolve(okResp({
        clip_start:0, clip_end:8, badge:'B', hook1:'[a]b', hook2:'c', speaker:'s', source:'x',
        hook_type:'질문형', captions:[{ start:0, end:8, lines:['1','2'] }], cuts:[{ prompt_en:'Pixar 3D style shot' }]
      }));
    };
    document.getElementById('toast').textContent = '';
    document.getElementById('aiStatus').textContent = '';
    document.getElementById('recStatus').textContent = '';
    await analyzeVideo();
    eq(__tabs[1].on, false, '사진 모드는 2번 탭으로 자동 전환하지 않음');
    has(document.getElementById('toast').textContent, '✅ 프롬프트·훅 생성 완료!', '완료 토스트');
    has(document.getElementById('toast').textContent, '[2. 미리보기·저장]', '토스트에서 미리보기 안내');
    has(document.getElementById('toast').textContent, 'Flow로 영상을 바꾸거나', '토스트에서 Flow 안내');
    eq(globalThis.__scrolled.length > 0 && globalThis.__scrolled[0][0], 'photoFlowArea', 'STEP 2 로 스크롤');
    eq(globalThis.__scrolled[0] ? globalThis.__scrolled[0][1] : null, 'smooth', '부드러운 스크롤');
    has(document.getElementById('recStatus').textContent, 'AI 분석 완료', '미리보기 상태줄');
    has(document.getElementById('aiStatus').textContent, '✅ 완료!', '1번 탭 상태줄 유지');
    has(document.getElementById('photoCuts').innerHTML, 'Video Frames', '컷 카드 Flow 안내');
    has(document.getElementById('photoCuts').innerHTML, 'Add start frame', '컷 카드 사진 첨부 안내');
    eq(aiAnalyzed, true, '분석 완료 → Flow 복사 잠금 해제');
    eq(__calls.length, 1, 'API 호출 1회');
  });

  await run('AI 분석 완료(영상 모드) → 2. 미리보기 · 저장 탭 자동 전환 유지 (v3.9.10 동작)', async function(){
    mode = 'video';
    videoFile = { name:'clip.mp4' };
    const v = document.getElementById('srcVid');
    v.duration = 12;
    extractKeyframes = function(){ return Promise.resolve([{ text:'[장면 1]' }]); };
    localStorage.setItem('pickle_gemini_api_key', 'KEY');
    __tabs.forEach(t => t.on = false);
    __panels.forEach(p => p.on = false);
    __calls = [];
    globalThis.__fetchImpl = function(){
      return Promise.resolve(okResp({
        clip_start:0, clip_end:12, badge:'B', hook1:'[a]b', hook2:'c', speaker:'s', source:'x',
        hook_type:'질문형', captions:[{ start:0, end:12, lines:['1','2'] }]
      }));
    };
    document.getElementById('toast').textContent = '';
    document.getElementById('aiStatus').textContent = '';
    await analyzeVideo();
    eq(__tabs[1].on, true, '영상 모드는 2번 탭 활성');
    eq(__panels[1].on, true, 'p1 패널 표시');
    has(document.getElementById('toast').textContent, '✅ AI 분석 완료!', '완료 토스트');
    has(document.getElementById('toast').textContent, '2. 미리보기 · 저장', '토스트 안내 탭');
  });

  await run('AI 분석 실패 시에는 탭을 바꾸지 않고 에러만 표시', async function(){
    __tabs.forEach(t => t.on = false);
    __panels.forEach(p => p.on = false);
    globalThis.__fetchImpl = function(){ return Promise.resolve(errResp(400, 'bad request')); };
    document.getElementById('aiStatus').textContent = '';
    await analyzeVideo();
    eq(__tabs[1].on, false, '실패 시 탭 유지');
    has(document.getElementById('aiStatus').textContent, '❌', '에러 표시');
  });

  await run('컷 복사 안내 — Flow 공식 주소 + Video 모드 순서', async function(){
    photos = [];
    photos.push({ img:{ naturalWidth:900, naturalHeight:1200 }, dir:1, dir2:-1, url:'blob:1', promptEn:'cut one', video:null });
    globalThis.copyText = function(){ return { then(cb){ cb(true); return this; } }; };
    const st = document.getElementById('aiStatus'); st.textContent = '';
    document.getElementById('toast').textContent = '';
    copyCutPrompt(0);
    has(document.getElementById('toast').textContent, '모델명 클릭 → Video → Video Frames', '복사 토스트 순서');
    has(st.textContent, 'https://flow.google.com/', '상태줄 공식 주소');
    has(st.textContent, 'Add start frame', '상태줄 사진 첨부');
    no(st.textContent, 'labs.google', '옛 주소 제거');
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

# 비동기 테스트 드레인 (마이크로태스크 실행)
jobs = 0
while jobs < 20000:
    try:
        if not ctx.execute_pending_job():
            break
    except Exception as e:
        print('JOB ERROR:', e)
        break
    jobs += 1
try:
    if not ctx.get('__done'):
        jobs2 = 0
        while jobs2 < 20000 and not ctx.get('__done'):
            if not ctx.execute_pending_job():
                break
            jobs2 += 1
except Exception:
    pass

log = []
try:
    n = ctx.eval('globalThis.__log.length')
    log = [ctx.eval(f'globalThis.__log[{i}]') for i in range(n)]
    log = [str(l) for l in log if l is not None]
except Exception as e:
    print('log read fail', e)

for line in log:
    print(line)
pass_n = sum(1 for l in log if l.startswith('PASS'))
fail_n = [l for l in log if l.startswith('FAIL')]
finished = bool(ctx.get('__done'))
print(f'-- {pass_n} PASS / {len(fail_n)} FAIL / async {"END" if finished else "MISSING"}')

# ── 마크업 검증 (HTML 소스 그대로) ──
steps = re.search(r'<div class="steps">(.*?)</div>', html, re.S).group(1)
guide = re.search(r'<div class="card guide">(.*?)</div>\s*</section>', html, re.S).group(1)
cutcard = re.search(r'return `<div class="cut".*?</div>`;', html, re.S)
cutcard = cutcard.group(0) if cutcard else ''
checks = [
    ('Flow 공식 주소 상수', "const FLOW_URL = 'https://flow.google.com/';" in html),
    ('옛 주소 링크 제거', 'href="https://labs.google/fx/tools/flow"' not in html),
    ('전체 복사 & Flow 링크', 'href="https://flow.google.com/" target="_blank" rel="noopener noreferrer" onclick="copyAllCutPromptsAndFlow(event)"' in html),
    ('컷 카드 Flow 링크', 'href="https://flow.google.com/" target="_blank" rel="noopener noreferrer" onclick="return copyCutPrompt(${i})"' in cutcard),
    ('3단계 안내에 공식 순서', 'class="flowhow"' in steps and '모델명 클릭 → Video → Video Frames → + Add start frame에 사진 넣고 → Ctrl+V 붙여넣기' in steps),
    ('3단계 안내 기본 이미지 모드', 'Nano Banana Pro' in steps),
    ('일괄 바 안내 블록', 'id="flowHowTo"' in html and '모델명 클릭 → Video → Video Frames' in html),
    ('컷 카드 안내 줄', 'hint cutflow' in cutcard and 'FLOW_STEPS_SHORT' in cutcard),
    ('사용설명서 Flow 순서 2곳 이상', guide.count('Video Frames') >= 2),
    ('사용설명서 120초·폴백 안내', '120초' in guide and '자동 전환' in guide),
    ('120초 상수', 'const API_TIMEOUT_MS = 120000;' in html),
    ('타임아웃 폴백 분기', "e.kind === 'timeout'" in html and '자동 전환해 다시 시도' in html),
    ('경과 시간 표시', 'function startElapsed' in html and '초 경과 (최대' in html),
    ('탭 자동 전환 호출', 'switchTab(1)' in html and 'function switchTab' in html),
    ('flowhow CSS', '.steps .flowhow' in html and '.hint.flowhow' in html and '.cut .hint.cutflow' in html),
    ('버전 v3.9.10 (index·README)', 'v3.9.10' in open('index.html', encoding='utf-8').read() and 'v3.9.10' in open('README.md', encoding='utf-8').read()),
]
markup_fail = 0
for name, ok in checks:
    print(('PASS ' if ok else 'FAIL ') + '[markup] ' + name)
    if not ok:
        markup_fail += 1

sys.exit(0 if (not fail_n and markup_fail == 0 and finished) else 1)
