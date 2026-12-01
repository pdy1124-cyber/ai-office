import re, sys
import quickjs

# v3.9.14 검증 — 종료·deprecated Gemini 모델을 체인에서 빼고 '살아 있는 Flash 모델'만 남겼는지
#   ① MODEL_CHAIN = gemini-3.8-flash → gemini-3.5-flash-lite → gemini-3.6-flash (순서 고정, 3개 · v3.9.16)
#   ② MODEL_CHAIN·MODEL_FALLBACK·MODEL_PRIMARY 어디에도 종료(2.0-flash)·자동 라우팅(2.5-flash)·
#      기존 사용자 전용(2.5-flash-lite) 모델이 없음 (소스 전체 검사)
#   ③ 모델마다 요청 URL 형식 정상 (v1beta/models/{모델}:generateContent?key=)
#   ④ 3개 모델 전부 네트워크 실패 → 그때만 에러(6회 호출·1.5초 대기 3회) + 세 모델명 안내
#   ⑤ 폴백 동작 유지(회귀) — 첫 모델 404 → 3.6-flash · 503 재시도 → 같은 모델 성공 · 사진 6장 시나리오
#   ⑥ 문서·마크업 — shorts.html 사용설명서 v3.9.14 항목, index.html·README.md v3.9.14 + 구 체인 문구 없음
html_path = sys.argv[1] if len(sys.argv) > 1 else 'shorts.html'
html = open(html_path, encoding='utf-8').read()
scripts = re.findall(r'<script[^>]*>(.*?)</script>', html, re.S)
assert len(scripts) == 1, len(scripts)
src = scripts[0]

stub = re.search(r"stub = r'''(.*?)'''", open('_dev/test_shorts_3d.py', encoding='utf-8').read(), re.S).group(1)

prelude = r'''
/* ── 계측용 스텁 (v3.9.14) — 체인 상수 + 폴백 회귀 ── */
globalThis.__calls = [];
globalThis.__plan = [];
globalThis.__sleeps = [];
globalThis.__statusLog = [];

globalThis.sleep = function(ms){ __sleeps.push(ms); return Promise.resolve(); };

const __origGet = document.getElementById;
document.getElementById = function(id){
  const el = __origGet.call(document, id);
  if ((id === 'aiStatus' || id === 'keyMsg') && el && !el.__watching) {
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
  document.getElementById('keyMsg').__realText = '';
}
const PING = [{ text: '연결 테스트입니다. "OK" 라고만 답하세요.' }];
'''

tests = r'''
function eq(a, b, msg){ if (a !== b) throw new Error((msg || '') + ' expected ' + b + ' got ' + a + ' :: ' + JSON.stringify(a)); }
function has(s, k, msg){ if (String(s).indexOf(k) < 0) throw new Error((msg || '누락') + ': ' + k + ' ← in: ' + String(s).substr(0, 300)); }
function no(s, k, msg){ if (String(s).indexOf(k) >= 0) throw new Error((msg || '있으면 안 됨') + ': ' + k); }
async function run(name, fn){
  try { await fn(); print('PASS ' + name); }
  catch(e){ print('FAIL ' + name + ' :: ' + (e && e.message || e)); }
}
function joined(){ return __statusLog.join(' || '); }
function st(){ return document.getElementById('aiStatus').__realText; }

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

/* ── ① 체인 상수: 살아 있는 Flash 3개, 순서 고정 ── */
(function(){
  try {
    const want = 'gemini-3.8-flash,gemini-3.5-flash-lite,gemini-3.6-flash';   // v3.9.16: 3.5-flash-lite가 2순위
    eq(MODEL_CHAIN.join(','), want, '체인 = 살아 있는 3개 모델(순서)');
    eq(MODEL_CHAIN.length, 3, '체인 길이 3');
    eq(MODEL_PRIMARY, 'gemini-3.8-flash', '1순위 = gemini-3.8-flash(GA 2026-09-02)');
    eq(MODEL_FALLBACK, 'gemini-3.6-flash', 'MODEL_FALLBACK = gemini-3.6-flash');
    ['gemini-2.0-flash', 'gemini-2.5-flash', 'gemini-2.5-flash-lite'].forEach(function(dead){
      no(MODEL_CHAIN.join(','), dead, '종료·자동 라우팅 모델 제외: ' + dead);
    });
    eq(NET_RETRY_DELAY_MS, 1500, '네트워크 재시도 1.5초 유지');
    eq(NET_RETRY_MAX, 1, '모델당 네트워크 재시도 1회 유지');
    MODEL_CHAIN.forEach(function(m){
      const u = apiUrl(m, 'KEY');
      eq(u, 'https://generativelanguage.googleapis.com/v1beta/models/' + encodeURIComponent(m) + ':generateContent?key=KEY', m + ' URL');
      no(u, 'undefined', m + ' 모델명 비어 있지 않음');
    });
    print('PASS [markup] 체인 상수·URL 형식 (3개)');
  } catch(e){ print('FAIL [markup] 체인 상수·URL 형식 :: ' + (e && e.message || e)); }
})();

(async function(){

  await run('네트워크만 6회(3개 모델 × 2) → 그때만 에러 · 세 모델명 안내', async function(){
    resetNet();
    __plan = [];
    let err = null;
    try { await requestGeminiSmart('KEY', PING, { timeoutMs: 20000, json: false, status: document.getElementById('aiStatus'), label: '테스트' }); }
    catch(e){ err = e; }
    if (!err) throw new Error('에러가 나야 하는데 성공했습니다');
    eq(err.kind, 'network', '마지막 에러 = network');
    eq(__calls.length, 6, '3개 모델 × 2회');
    eq(modelsCalled().join(','), [MODEL_CHAIN[0], MODEL_CHAIN[0], MODEL_CHAIN[1], MODEL_CHAIN[1], MODEL_CHAIN[2], MODEL_CHAIN[2]].join(','), '체인 순서대로 시도');
    eq(__sleeps.length, 3, '모델마다 1.5초 대기 1회');
    eq(__sleeps.filter(x => x === 1500).length, 3, '대기 모두 1.5초');
    has(err.message, MODEL_CHAIN[0] + ' · ' + MODEL_CHAIN[1] + ' · ' + MODEL_CHAIN[2], '실패한 세 모델명 안내');
    no(err.message, '2.0-flash', '종료 모델명 안내 없음');
    has(st(), '❌', '상태줄 에러');
  });

  await run('첫 모델 404(없는 모델) → 2순위 모델로 폴백 성공 (재시도 없음)', async function(){
    resetNet();
    __plan = [{ status:404, msg:'models/gemini-3.8-flash is not found for API version v1beta' }, planOk()];
    const got = await requestGeminiSmart('KEY', PING, { timeoutMs: 20000, json: false, status: document.getElementById('aiStatus'), label: '테스트' });
    eq(got.model, MODEL_CHAIN[1], '두 번째 모델로 폴백');
    eq(modelsCalled().join(','), MODEL_CHAIN[0] + ',' + MODEL_CHAIN[1], '호출 2회');
    eq(__sleeps.length, 0, '404 는 대기 없이 다음 모델');
  });

  await run('2순위 모델이 503 → 1.5초·3초 재시도 후 같은 모델 성공 (회귀)', async function(){
    resetNet();
    __plan = [{ status:404, msg:'not found' }, { status:503 }, { status:503 }, planOk()];
    const got = await requestGeminiSmart('KEY', PING, { timeoutMs: 20000, json: false, status: document.getElementById('aiStatus'), label: '테스트' });
    eq(got.model, MODEL_CHAIN[1], '2순위 모델에서 성공');
    eq(__sleeps.join(','), '1500,3000', '1.5초 → 3초');
    has(joined(), '잠시 서버 혼잡(503)', '혼잡 안내');
  });

  await run('키 연결 테스트 — 1순위가 죽어 있으면 실제 쓴 모델을 알려준다', async function(){
    resetNet();
    localStorage.setItem('pickle_gemini_api_key', 'KEY');
    document.getElementById('apiKey').value = 'KEY';
    __plan = [{ status:404, msg:'models/gemini-3.8-flash is not found for API version v1beta' }, planOk()];
    await testKey();
    const msg = document.getElementById('keyMsg').__realText;
    has(msg, '✅ 연결 정상', '연결 정상');
    has(msg, 'gemini-3.8-flash 대신 ' + MODEL_CHAIN[1] + ' 자동 사용', '대체 모델 표기');
  });

  await run('사진 6장 AI 분석 — 1순위 404 여도 다음 모델로 완료(사진 보존·잠금 해제)', async function(){
    sixPhotos(); resetNet();
    localStorage.setItem('pickle_gemini_api_key', 'KEY');
    __plan = [{ status:404, msg:'not found' },
              { ok:true, body:{ candidates:[{ content:{ parts:[{ text: JSON.stringify(AIOBJ) }] } }] } }];
    document.getElementById('toast').textContent = '';
    await analyzeVideo();
    eq(__calls.length, 2, '1순위 실패 → 다음 모델 성공');
    eq(aiAnalyzed, true, '분석 완료');
    eq(photos[0].promptEn, 'AI cut one', '프롬프트 반영');
    eq(photos[5].promptEn, 'AI cut six', '6컷 반영');
    has(document.getElementById('toast').textContent, '✅ 프롬프트·훅 생성 완료', '완료 토스트');
    eq(document.getElementById('aiBtn').disabled, false, '버튼 복구');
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

# ── 소스·문서 검사 ──
index_html = open('index.html', encoding='utf-8').read()
readme = open('README.md', encoding='utf-8').read()
chain_line = [l for l in src.splitlines() if l.startswith('const MODEL_CHAIN')]
checks = [
    ('MODEL_CHAIN 선언 1줄', len(chain_line) == 1),
    ('MODEL_CHAIN = 살아 있는 3개',
     bool(chain_line) and "['gemini-3.8-flash', 'gemini-3.5-flash-lite', 'gemini-3.6-flash']" in chain_line[0]),
    ('MODEL_CHAIN 에 종료 모델 없음',
     bool(chain_line) and all(d not in chain_line[0] for d in ('2.0-flash', '2.5-flash'))),
    ('MODEL_FALLBACK = 3.6-flash', "const MODEL_FALLBACK = 'gemini-3.6-flash'" in src),
    ('MODEL_PRIMARY = 3.8-flash', "const MODEL_PRIMARY = 'gemini-3.8-flash'" in src),
    ('주석 체인 갱신(3.8 → 3.5-flash-lite → 3.6)', 'gemini-3.8-flash → 3.5-flash-lite → 3.6-flash 순으로 내려가며' in src),
    ('코드에 구 모델 문자열 없음(주석 설명 제외)',
     all(("'" + d + "'") not in src and ('"' + d + '"') not in src
         for d in ('gemini-2.0-flash', 'gemini-2.5-flash', 'gemini-2.5-flash-lite'))),
    ('사용설명서 v3.9.14 항목', '<b>모델 체인(v3.9.14)</b>' in html),
    ('사용설명서 구 체인 문구 없음', '2.5-flash → 2.5-flash-lite → 2.0-flash' not in html),
    ('index.html v3.9.14 이상', ('Park Lab AI Office v3.9.14' in index_html) or ('Park Lab AI Office v3.9.15' in index_html) or ('Park Lab AI Office v3.9.16' in index_html) or ('Park Lab AI Office v3.9.17' in index_html) or ('Park Lab AI Office v3.9.18' in index_html) or ('Park Lab AI Office v3.9.19' in index_html) or ('Park Lab AI Office v3.9.20' in index_html) or ('Park Lab AI Office v3.9.21' in index_html or ('Park Lab AI Office v3.9.22' in index_html or ('Park Lab AI Office v3.9.23' in index_html or 'Park Lab AI Office v3.9.24' in index_html))) or (('Park Lab AI Office v3.9.22' in index_html or ('Park Lab AI Office v3.9.23' in index_html or 'Park Lab AI Office v3.9.24' in index_html)))),
    ('index.html 업데이트 내역 v3.9.14', 'ai-office v3.9.14 쇼츠 모델 체인 교체' in index_html),
    ('index.html 구 체인 문구 없음', '2.5-flash → 2.5-flash-lite → 2.0-flash' not in index_html),
    ('README.md v3.9.14 섹션', '## v3.9.14 종료된 Gemini 폴백 모델 교체' in readme),
    ('README.md 구 체인 문구 없음', '2.5-flash → 2.5-flash-lite → 2.0-flash' not in readme),
]
markup_fail = 0
for name, ok in checks:
    print(('PASS ' if ok else 'FAIL ') + '[markup] ' + name)
    if not ok:
        markup_fail += 1

sys.exit(0 if (not fail_n and markup_fail == 0 and finished) else 1)
