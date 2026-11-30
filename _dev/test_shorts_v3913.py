import re, sys
import quickjs

# v3.9.13 검증 — 모바일(삼성 인터넷)에서 'Failed to fetch' (e.kind === 'network') 로 즉시 중단되던 문제
#   ① 네트워크 에러는 그 모델에서 1.5초 후 1회 재시도 (상태줄 '⏳ 네트워크 불안정 — 1.5초 후 재시도')
#   ② 그래도 network 면 다음 폴백 모델로 넘어가 재시도 ('🔁 다음 모델로 재시도')
#   ③ 모든 모델이 network 면 그때만 에러 (마지막 에러 = network) — 원인·다음 행동 안내
#   ④ 503·429 재시도, 404(없는 모델) 폴백, 401 즉시 안내는 그대로 (회귀)
#   ⑤ MODEL_CHAIN 각 모델의 요청 URL 형식이 정상 (v1beta/models/{model}:generateContent?key=)
html_path = sys.argv[1] if len(sys.argv) > 1 else 'shorts.html'
html = open(html_path, encoding='utf-8').read()
scripts = re.findall(r'<script[^>]*>(.*?)</script>', html, re.S)
assert len(scripts) == 1, len(scripts)
src = scripts[0]

stub = re.search(r"stub = r'''(.*?)'''", open('_dev/test_shorts_3d.py', encoding='utf-8').read(), re.S).group(1)

prelude = r'''
/* ── 계측용 확장 스텁 (v3.9.13) — 네트워크 재시도/폴백 검증 ── */
globalThis.__calls = [];      // Gemini 요청 URL (호출 순서대로)
globalThis.__plan = [];       // 순서대로 응답: {net:true} | {status:503} | {status:404} | {ok:true, body:{...}}
globalThis.__sleeps = [];     // sleep(ms) 로 대기한 시간
globalThis.__statusLog = [];  // 상태줄에 찍힌 문구 (전부 기록)

// 테스트에서는 실제로 기다리지 않고 sleep 을 즉시 통과시키되, 요청한 시간은 기록한다
globalThis.sleep = function(ms){ __sleeps.push(ms); return Promise.resolve(); };

const __origGet = document.getElementById;
document.getElementById = function(id){
  const el = __origGet.call(document, id);
  if (id === 'aiStatus' && el && !el.__watching) {
    el.__watching = true;
    el.__realText = el.textContent;
    Object.defineProperty(el, 'textContent', {
      get(){ return el.__realText; },
      set(v){ el.__realText = String(v); __statusLog.push(String(v)); }
    });
  }
  return el;
};

globalThis.fetch = function(url, opts){
  __calls.push(String(url));
  const p = __plan.length ? __plan.shift() : { net: true };
  if (p.net) return Promise.reject(new TypeError('Failed to fetch'));
  if (p.status) {
    return Promise.resolve({ ok:false, status:p.status, statusText:'ERR', text: function(){
      return Promise.resolve(JSON.stringify({ error:{ code:p.status, message: p.msg || 'boom' } }));
    } });
  }
  return Promise.resolve({ ok:true, status:200, statusText:'OK', text: function(){
    return Promise.resolve(JSON.stringify(p.body));
  } });
};
function modelOf(url){
  const m = /models\/([^:]+):generateContent/.exec(String(url));
  return m ? decodeURIComponent(m[1]) : null;
}
function modelsCalled(){ return __calls.map(modelOf); }
function planOk(body){ return { ok:true, body: body || { candidates:[{ content:{ parts:[{ text:'OK' }] } }] } }; }

function resetNet(){
  __calls = []; __plan = []; __sleeps = []; __statusLog = [];
  document.getElementById('aiStatus').__realText = '';
}
const PING = [{ text: '연결 테스트입니다. "OK" 라고만 답하세요.' }];
'''

tests = r'''
function T(name, fn){ try { fn(); print('PASS ' + name); } catch(e){ print('FAIL ' + name + ' :: ' + (e && e.message || e)); } }
function eq(a, b, msg){ if (a !== b) throw new Error((msg || '') + ' expected ' + b + ' got ' + a + ' :: ' + JSON.stringify(a)); }
function has(s, k, msg){ if (String(s).indexOf(k) < 0) throw new Error((msg || '누락') + ': ' + k + ' ← in: ' + String(s).substr(0, 300)); }
function no(s, k, msg){ if (String(s).indexOf(k) >= 0) throw new Error((msg || '있으면 안 됨') + ': ' + k); }
async function run(name, fn){
  try { await fn(); print('PASS ' + name); }
  catch(e){ print('FAIL ' + name + ' :: ' + (e && e.message || e)); }
}
function joined(){ return __statusLog.join(' || '); }
function st(){ return document.getElementById('aiStatus').__realText; }

/* ── 실제 사용자 시나리오: 사진 6장 + AI 버튼 (quickjs 는 async 함수 안 '일반 function 선언 뒤 await'를 못 읽어 밖에 둔다) ── */
const AIOBJ = {
  clip_start:0, clip_end:16, badge:'B', hook1:'[a]b', hook2:'c', speaker:'s', source:'x',
  hook_type:'질문형', captions:[{ start:0, end:16, lines:['1','2'] }],
  cuts:[{ prompt_en:'AI cut one' }, { prompt_en:'AI cut two' }, { prompt_en:'AI cut three' },
        { prompt_en:'AI cut four' }, { prompt_en:'AI cut five' }, { prompt_en:'AI cut six' }]
};
function sixPhotos(){
  mode = 'photo';
  photos = [];
  for (let i = 0; i < 6; i++) {
    photos.push({ img:{ naturalWidth:900, naturalHeight:1200 }, dir: i%2?-1:1, dir2: i%3===2?1:-1,
                  url:'blob:p'+i, promptEn:'base prompt ' + (i + 1), video:null });
  }
  aiAnalyzed = false;
  renderPhotos();
}

/* ── 상수·URL 형식 (v3.9.13 — MODEL_CHAIN 4개 모델 주소 점검) ── */
T('apiUrl — 4개 모델 모두 v1beta/models/{모델}:generateContent?key= 형식', function(){
  eq(MODEL_CHAIN.join(','), 'gemini-3.8-flash,gemini-2.5-flash,gemini-2.5-flash-lite,gemini-2.0-flash', '체인 순서');
  eq(NET_RETRY_DELAY_MS, 1500, '네트워크 재시도 1.5초');
  eq(NET_RETRY_MAX, 1, '모델당 네트워크 재시도 1회');
  MODEL_CHAIN.forEach(function(m){
    const u = apiUrl(m, 'KEY');
    eq(u, 'https://generativelanguage.googleapis.com/v1beta/models/' + encodeURIComponent(m) + ':generateContent?key=KEY', m + ' URL');
    has(u, 'https://generativelanguage.googleapis.com/v1beta/models/', m + ' 정상 엔드포인트');
    no(u, 'models/models', m + ' models 중복 없음');
    no(u, 'undefined', m + ' 모델명 비어 있지 않음');
  });
  eq(apiUrl('gemini-2.5-flash', 'a+b/c'), 'https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key=a%2Bb%2Fc', '키 인코딩');
  eq(MODEL_PRIMARY, MODEL_CHAIN[0], '첫 모델 = 1순위');
});

(async function(){

  await run('network 1회 → 1.5초 후 같은 모델 재시도 성공 (모델 안 바뀜)', async function(){
    resetNet();
    __plan = [{ net:true }, planOk()];
    const got = await requestGeminiSmart('KEY', PING, { timeoutMs: 20000, json: false, status: document.getElementById('aiStatus'), label: '테스트' });
    eq(got.model, 'gemini-3.8-flash', '첫 모델로 성공');
    eq(__calls.length, 2, 'API 호출 2회 (실패 1 + 재시도 1)');
    eq(modelsCalled().join(','), 'gemini-3.8-flash,gemini-3.8-flash', '같은 모델로 재시도');
    eq(__sleeps.length, 1, '재시도 대기 1회');
    eq(__sleeps[0], 1500, '대기 1.5초');
    has(joined(), '⏳ 네트워크 불안정 — 1.5초 후 재시도', '상태줄 네트워크 재시도 안내');
    no(joined(), '❌', '성공했으므로 에러 표시 없음');
  });

  await run('network 2회 → 다음 모델(2.5-flash)로 폴백 성공 · 모델당 재시도는 1회뿐', async function(){
    resetNet();
    __plan = [{ net:true }, { net:true }, planOk()];
    const got = await requestGeminiSmart('KEY', PING, { timeoutMs: 20000, json: false, status: document.getElementById('aiStatus'), label: '테스트' });
    eq(got.model, 'gemini-2.5-flash', '두 번째 모델로 성공');
    eq(modelsCalled().join(','), 'gemini-3.8-flash,gemini-3.8-flash,gemini-2.5-flash', '3.8 두 번 → 2.5 한 번');
    eq(__sleeps.length, 1, '3.8 에서만 재시도 대기(2.5 는 바로 성공)');
    eq(__sleeps[0], 1500, '1.5초');
    has(joined(), '🔁 다음 모델로 재시도', '상태줄 다음 모델 안내');
    has(joined(), 'gemini-2.5-flash(으)로 넘어갑니다', '어느 모델로 넘어가는지');
  });

  await run('network 2회 → 2회 → 세 번째 모델(2.5-flash-lite)까지 내려가 성공', async function(){
    resetNet();
    __plan = [{ net:true }, { net:true }, { net:true }, { net:true }, planOk()];
    const got = await requestGeminiSmart('KEY', PING, { timeoutMs: 20000, json: false, status: document.getElementById('aiStatus'), label: '테스트' });
    eq(got.model, 'gemini-2.5-flash-lite', '세 번째 모델로 성공');
    eq(modelsCalled().join(','), 'gemini-3.8-flash,gemini-3.8-flash,gemini-2.5-flash,gemini-2.5-flash,gemini-2.5-flash-lite', '모델마다 2회씩');
    eq(__sleeps.length, 2, '모델 2개에서만 재시도 대기');
    no(joined(), '❌', '끝까지 에러 없음');
  });

  await run('네트워크만 8회(4개 모델 × 2) → 그때 마지막 에러(network) + 원인 안내', async function(){
    resetNet();
    __plan = [];
    let err = null;
    try { await requestGeminiSmart('KEY', PING, { timeoutMs: 20000, json: false, status: document.getElementById('aiStatus'), label: '테스트' }); }
    catch(e){ err = e; }
    if (!err) throw new Error('에러가 나야 하는데 성공했습니다');
    eq(err.kind, 'network', '마지막 에러 종류 = network');
    eq(__calls.length, 8, '4개 모델 × 2회');
    eq(__sleeps.length, 4, '모델마다 1회씩 1.5초 대기');
    eq(__sleeps.filter(x => x === 1500).length, 4, '대기는 모두 1.5초');
    has(err.message, 'Failed to fetch', '원인 표기');
    has(err.message, '네트워크 요청이 계속 막혔습니다', '사용자 안내');
    has(err.message, 'Wi-Fi·모바일 데이터를 껐다 켜고', '다음 행동 안내');
    has(st(), '❌', '상태줄 에러 표시');
    no(joined(), '❌ ❌', '❌ 중복 없음');
  });

  await run('마지막 폴백 모델이 404(서비스 종료 모델)로 끝나도 회선 문제로 안내', async function(){
    // gemini-2.0-flash 는 2026-06-01 종료 → 404. 그 앞 모델들이 네트워크로 죽으면 '모델 없음'이 아니라 네트워크 안내가 나와야 한다
    resetNet();
    __plan = [{ net:true }, { net:true }, { net:true }, { net:true }, { net:true }, { net:true },
              { status:404, msg:'models/gemini-2.0-flash is not found for API version v1beta' }];
    let err = null;
    try { await requestGeminiSmart('KEY', PING, { timeoutMs: 20000, json: false, status: document.getElementById('aiStatus'), label: '테스트' }); }
    catch(e){ err = e; }
    if (!err) throw new Error('에러가 나야 합니다');
    eq(err.kind, 'network', '404 로 끝나도 네트워크 안내');
    has(err.message, '네트워크 요청이 계속 막혔습니다', '회선 문제 안내');
    no(err.message, 'not found', '400/404 문구로 끝나지 않음');
  });

  await run('404(없는 모델)은 네트워크 재시도 없이 바로 다음 모델로 (회귀)', async function(){
    resetNet();
    __plan = [{ status:404, msg:'models/gemini-3.8-flash is not found for API version v1beta' }, planOk()];
    const got = await requestGeminiSmart('KEY', PING, { timeoutMs: 20000, json: false, status: document.getElementById('aiStatus'), label: '테스트' });
    eq(got.model, 'gemini-2.5-flash', '다음 모델로 폴백');
    eq(__calls.length, 2, '호출 2회 (재시도 없음)');
    eq(__sleeps.length, 0, '대기 없음');
  });

  await run('503 혼잡 재시도 1.5초·3초 유지 (회귀)', async function(){
    resetNet();
    __plan = [{ status:503, msg:'high demand' }, { status:503, msg:'high demand' }, planOk()];
    const got = await requestGeminiSmart('KEY', PING, { timeoutMs: 20000, json: false, status: document.getElementById('aiStatus'), label: '테스트' });
    eq(got.model, 'gemini-3.8-flash', '같은 모델에서 성공');
    eq(__calls.length, 3, '첫 시도 + 재시도 2회');
    eq(__sleeps.join(','), '1500,3000', '1.5초 → 3초');
    has(joined(), '잠시 서버 혼잡(503)', '상태줄 혼잡 안내');
  });

  await run('401 은 재시도·폴백 없이 즉시 안내 (회귀)', async function(){
    resetNet();
    __plan = [{ status:401, msg:'API key not valid' }, planOk()];
    let err = null;
    try { await requestGeminiSmart('KEY', PING, { timeoutMs: 20000, json: false, status: document.getElementById('aiStatus'), label: '테스트' }); }
    catch(e){ err = e; }
    if (!err) throw new Error('401 인데 성공했습니다');
    eq(err.kind, 'http', 'http 에러');
    eq(err.status, 401, '상태코드 401');
    eq(__calls.length, 1, '재시도 없음');
    eq(__sleeps.length, 0, '대기 없음');
  });

  await run('network 와 503 이 섞여도 무한 재시도 없이 다음 모델로', async function(){
    resetNet();
    __plan = [{ net:true }, { status:503 }, { status:503 }, planOk()];
    const got = await requestGeminiSmart('KEY', PING, { timeoutMs: 20000, json: false, status: document.getElementById('aiStatus'), label: '테스트' });
    eq(got.model, 'gemini-2.5-flash', '다음 모델에서 성공');
    eq(__calls.length, 4, '호출 4회 (3.8: network→재시도→503→503 / 2.5: 성공)');
  });

  await run('사진 6장 AI 분석 — 첫 요청 Failed to fetch 여도 재시도로 완료 (중단되지 않음)', async function(){
    sixPhotos(); resetNet();
    localStorage.setItem('pickle_gemini_api_key', 'KEY');
    __plan = [{ net:true }, { ok:true, body:{ candidates:[{ content:{ parts:[{ text: JSON.stringify(AIOBJ) }] } }] } }];
    document.getElementById('toast').textContent = '';
    await analyzeVideo();
    eq(__calls.length, 2, '실패 1 → 재시도 1');
    eq(aiAnalyzed, true, '분석 완료 → Flow 복사 잠금 해제');
    eq(photos[0].promptEn, 'AI cut one', 'AI 프롬프트 반영');
    eq(photos[5].promptEn, 'AI cut six', '6컷까지 반영');
    has(document.getElementById('toast').textContent, '✅ 프롬프트·훅 생성 완료', '완료 토스트');
    has(st(), '✅ 완료!', '상태줄 완료');
    no(joined(), '❌', '에러 표시 없음');
    eq(document.getElementById('aiBtn').disabled, false, '버튼 다시 활성');
  });

  await run('사진 6장 AI 분석 — 전 모델 네트워크 끊김일 때만 ❌ + 사진 보존·버튼 복구', async function(){
    sixPhotos(); resetNet();
    localStorage.setItem('pickle_gemini_api_key', 'KEY');
    __plan = [];
    document.getElementById('toast').textContent = '';
    await analyzeVideo();
    eq(__calls.length, 8, '4개 모델 × 2회 시도');
    eq(aiAnalyzed, false, '분석 실패 → 잠금 유지');
    eq(photos.length, 6, '넣어 둔 사진 6장 그대로');
    has(st(), '❌', '상태줄 에러');
    has(st(), '네트워크 요청이 계속 막혔습니다', '원인 안내');
    has(st(), '사진은 그대로 남아 있습니다', '사진 보존 안내');
    no(st(), '❌ ❌', '❌ 중복 없음');
    eq(document.getElementById('aiBtn').disabled, false, '버튼 다시 활성');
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

log = []
try:
    n = ctx.eval('globalThis.__log.length')
    log = [ctx.eval(f'globalThis.__log[{i}]') for i in range(n)]
except Exception as e:
    print('log read fail', e)

log = [x for x in log if x]
for line in log:
    print(line)
pass_n = sum(1 for l in log if l.startswith('PASS'))
fail_n = [l for l in log if l.startswith('FAIL')]
finished = bool(ctx.get('__done'))
print(f'-- {pass_n} PASS / {len(fail_n)} FAIL / async {"END" if finished else "MISSING"}')

# ── 소스·마크업 검사 (shorts.html / index.html / README.md) ──
checks = [
    ('network 재시도 상수', 'const NET_RETRY_DELAY_MS = 1500;' in src and 'const NET_RETRY_MAX = 1;' in src),
    ('network 분기 존재', "if (e.kind === 'network')" in src),
    ('network 재시도 상태줄', '⏳ 네트워크 불안정 — ${(NET_RETRY_DELAY_MS / 1000).toFixed(1)}초 후 재시도' in src),
    ('다음 모델 상태줄', '🔁 다음 모델로 재시도' in src),
    ('네트워크 재시도 prefix', '🌐 네트워크 재시도 — ${model} ${label}' in src),
    ('전 모델 네트워크 안내', '네트워크 요청이 계속 막혔습니다 (Failed to fetch)' in src),
    ('재시도 1회 제한', 'if (netTries < NET_RETRY_MAX)' in src),
    ('사용설명서 네트워크 항목', '<b>네트워크가 끊겨도</b>' in html and 'v3.9.13' in html),
]
markup_fail = 0
for name, ok in checks:
    print(('PASS ' if ok else 'FAIL ') + '[markup] ' + name)
    if not ok:
        markup_fail += 1

sys.exit(0 if (not fail_n and markup_fail == 0 and finished) else 1)