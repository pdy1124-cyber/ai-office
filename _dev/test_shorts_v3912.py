import re, sys
import quickjs

# v3.9.12 검증 — 사진 모드 동선 재배치: ① 사진 올리기 → ② AI 분석 → ③ Flow 복사·영상 교체
#   ① 사진 목록은 썸네일/순서/빼기만 (#photoThumbs) · 컷 프롬프트·Flow 버튼은 #photoFlowArea(='AI 분석' 버튼 아래)
#   ② AI 분석(aiAnalyzed) 전에는 📋 전체 복사 / 🎬 전체 복사 & Flow 열기 / 컷별 🎬 복사 & Flow 열기 가
#      잠기고(aria-disabled·locked) 클릭해도 복사·새 탭 없이 안내만 → 기본 문장으로 Flow 코인을 날리지 않는다
#   ③ 사진 모드 분석 완료 시 2번 탭으로 튕기지 않고 STEP 2 로 스크롤 + '✅ 프롬프트·훅 생성 완료!' 토스트
#   ④ 영상 모드는 v3.9.10 그대로 2번 탭 자동 전환 (test_shorts_v3910.py 에서 검증)
html_path = sys.argv[1] if len(sys.argv) > 1 else 'shorts.html'
html = open(html_path, encoding='utf-8').read()
scripts = re.findall(r'<script[^>]*>(.*?)</script>', html, re.S)
assert len(scripts) == 1, len(scripts)
src = scripts[0]

stub = re.search(r"stub = r'''(.*?)'''", open('_dev/test_shorts_3d.py', encoding='utf-8').read(), re.S).group(1)

prelude = r'''
/* ── 계측용 스텁 확장 (v3.9.12) ── */
globalThis.__clipped = [];        // copyText 로 넘어간 텍스트
globalThis.__scrolled = [];       // scrollIntoView 기록
globalThis.__prevented = 0;       // preventDefault 횟수
globalThis.__opened = 0;          // window.open 횟수
function __patch(el){
  if (!el || el.__patched) return el;
  el.__patched = true;
  el.__setAttrs = {};
  el.setAttribute = function(k, v){ this.__setAttrs[k] = String(v); };
  el.getAttribute = function(k){ return Object.prototype.hasOwnProperty.call(this.__setAttrs, k) ? this.__setAttrs[k] : null; };
  el.hasAttribute = function(k){ return Object.prototype.hasOwnProperty.call(this.__setAttrs, k); };
  el.removeAttribute = function(k){ delete this.__setAttrs[k]; };
  el.__cls = {};
  el.classList = {
    add(c){ el.__cls[c] = 1; },
    remove(c){ delete el.__cls[c]; },
    toggle(c, on){ if (on === undefined) on = !el.__cls[c]; if (on) el.__cls[c] = 1; else delete el.__cls[c]; },
    contains(c){ return !!el.__cls[c]; }
  };
  el.scrollIntoView = function(o){ globalThis.__scrolled.push([this.id, o && o.behavior]); };
  return el;
}
const __origCreate = document.createElement;
document.createElement = function(t){ return __patch(__origCreate.call(document, t)); };
const __origGet = document.getElementById;
document.getElementById = function(id){ return __patch(__origGet.call(document, id)); };
globalThis.__els['srcVid'] = __origGet('srcVid');
// 이미지 로더 스텁 (loadPhotos 경로)
globalThis.Image = function(){
  const o = { naturalWidth:900, naturalHeight:1200, onload:null, onerror:null };
  Object.defineProperty(o, 'src', { set(v){ o._src = v; if (o.onload) o.onload(); }, get(){ return o._src; } });
  return o;
};
globalThis.window.open = function(){ __opened++; return null; };
// 복사는 실클립보드 대신 인자만 기록 (실클립보드는 실브라우저 검증에서)
globalThis.copyText = function(t){ __clipped.push(String(t)); return Promise.resolve(true); };
function drain(){ for (let i = 0; i < 8; i++) Promise.resolve(); }
globalThis.__drain = drain;
'''

tests = r'''
function T(name, fn){ try { fn(); print('PASS ' + name); } catch(e){ print('FAIL ' + name + ' :: ' + (e && e.message || e)); } }
async function run(name, fn){
  try { await fn(); print('PASS ' + name); }
  catch(e){ print('FAIL ' + name + ' :: ' + (e && e.message || e) + ' || ' + (e && e.stack || '')); }
}
function eq(a, b, msg){ if (a !== b) throw new Error((msg || '') + ' expected ' + b + ' got ' + a); }
function has(s, k, msg){ if (String(s).indexOf(k) < 0) throw new Error((msg || '누락') + ': ' + k); }
function no(s, k, msg){ if (String(s).indexOf(k) >= 0) throw new Error((msg || '있으면 안 됨') + ': ' + k); }
function photo(seed, prompt){
  photos.push({ img:{ naturalWidth:900, naturalHeight:1200 }, dir: seed%2?-1:1, dir2: seed%3===2?1:-1,
                url:'blob:p'+seed, promptEn: prompt, video:null });
}
function sixPhotos(prompts){
  photos = [];
  aiAnalyzed = false;
  for (let i = 0; i < (prompts ? prompts.length : 4); i++) photo(i, prompts ? prompts[i] : ('base prompt ' + (i + 1)));
  renderPhotos();
}
function resetSpy(){ __clipped = []; __scrolled = []; __prevented = 0; __opened = 0;
  document.getElementById('toast').textContent = ''; document.getElementById('aiStatus').textContent = ''; }
function gateHint(){ return document.getElementById('flowGateHint').innerHTML; }
function lockedOf(id){ return document.getElementById(id).classList.contains('locked'); }
function ariaOf(id){ return document.getElementById(id).getAttribute('aria-disabled'); }

T('boot — 사진 모드 STEP 2 는 처음에 숨김·잠금 (영상 모드 기본)', function(){
  eq(document.getElementById('photoFlowArea').style.display, 'none', '영상 모드에서는 숨김');
  has(gateHint(), '🔒', '잠금 안내문');
  has(gateHint(), 'AI로 Flow 프롬프트 · 훅 자동 생성', '먼저 누를 버튼 이름');
  eq(lockedOf('copyAllBtn'), true, '📋 전체 복사 잠금');
  eq(lockedOf('copyAllFlowBtn'), true, '🎬 전체 복사 & Flow 열기 잠금');
});

T('setMode(photo) — STEP 2 표시 + AI 버튼 라벨이 사진용/기본으로 바뀐다', function(){
  setMode('photo', null);
  eq(document.getElementById('photoFlowArea').style.display, '', '사진 모드에서 STEP 2 표시');
  eq(document.getElementById('aiBtn').textContent, '✨ AI로 Flow 프롬프트 · 훅 자동 생성', '사진 모드 라벨');
  setMode('video', null);
  eq(document.getElementById('aiBtn').textContent, '✨ AI로 하이라이트·훅·자막 자동 생성', '영상 모드 라벨');
  eq(document.getElementById('photoFlowArea').style.display, 'none', '영상 모드에서 다시 숨김');
  setMode('photo', null);
});

T('사진 목록(썸네일 바)은 썸네일·순서·빼기만 — 프롬프트 칸은 STEP 2 컷 카드에만', function(){
  sixPhotos();
  const thumbs = document.getElementById('photoThumbs').innerHTML;
  eq((thumbs.match(/class=\"pt/g) || []).length, 4, '썸네일 4개');
  has(thumbs, '<span class=\"n\">1</span>', '1번 순서 배지');
  has(thumbs, 'removePhoto(', '빼기 버튼');
  no(thumbs, 'textarea', '썸네일 바에는 프롬프트 칸 없음');
  no(thumbs, 'Flow 열기', '썸네일 바에는 Flow 버튼 없음');
  const cuts = document.getElementById('photoCuts').innerHTML;
  eq((cuts.match(/class=\"prompt\"/g) || []).length, 4, '컷 카드 프롬프트 4개');
  eq((cuts.match(/복사 &amp; Flow 열기/g) || []).length, 4, '컷 카드 Flow 버튼 4개');
  no(document.getElementById('photoCuts').innerHTML, 'original', '깨진 문자열 없음');
});

(async function(){
  await run('AI 분석 전 — 📋 전체 복사: 복사 없이 잠금 안내(코인 보호)', async function(){
    sixPhotos(); resetSpy();
    copyAllCutPrompts();
    await __drain();
    eq(__clipped.length, 0, '클립보드 복사 없음');
    has(document.getElementById('toast').textContent, 'AI 분석 전에는 Flow 복사가 잠깁니다', '안내 토스트');
    has(document.getElementById('toast').textContent, 'AI로 Flow 프롬프트', '먼저 누를 버튼');
    has(document.getElementById('aiStatus').textContent, 'Flow는 열리지 않았습니다', '상태줄 코인 보호 안내');
  });

  await run('AI 분석 전 — 🎬 전체 복사 & Flow 열기: 새 탭(Flow)도 열지 않는다', async function(){
    sixPhotos(); resetSpy();
    let prevented = 0;
    const ret = copyAllCutPromptsAndFlow({ preventDefault(){ prevented++; } });
    await __drain();
    eq(ret, false, '<a> 기본 동작 차단(false 반환)');
    eq(prevented, 1, 'preventDefault 1회');
    eq(__clipped.length, 0, '복사 없음');
    eq(__opened, 0, 'window.open 없음');
    has(document.getElementById('toast').textContent, 'AI 분석 전에는 Flow 복사가 잠깁니다', '잠금 토스트');
  });

  await run('AI 분석 전 — 컷별 🎬 복사 & Flow 열기: 복사·새 탭 없이 그 컷 안내', async function(){
    sixPhotos(); resetSpy();
    const ret = copyCutPrompt(1);
    await __drain();
    eq(ret, false, '컷 링크 기본 동작 차단');
    eq(__clipped.length, 0, '복사 없음');
    has(document.getElementById('aiStatus').textContent, '컷 2', '어느 컷인지 안내');
    eq(lockedOf('copyAllBtn'), true, '일괄 버튼도 여전히 잠금');
  });

  await run('컷 프롬프트를 직접 고치면 그 컷만 즉시 사용 가능 (나머지는 잠금 유지)', async function(){
    sixPhotos(); resetSpy();
    setPrompt(1, 'hand edited prompt for cut 2');
    const ret = copyCutPrompt(1);
    await __drain();
    eq(ret, true, '수정한 컷은 복사 허용');
    eq(__clipped[0], 'hand edited prompt for cut 2', '수정한 문장이 그대로 복사');
    eq(lockedOf('copyAllBtn'), true, '일부만 고쳤을 때 일괄 복사는 잠금 유지(기본 문장 섞임 방지)');
    has(gateHint(), '직접 고친 컷은 바로 복사', '일부 수정 상태 안내문');
    resetSpy();
    eq(copyCutPrompt(0), false, '수정 안 한 컷은 여전히 잠금');
    await __drain();
    eq(__clipped.length, 0, '잠긴 컷은 복사 없음');
    photos.forEach(p => p.edited = true); renderPhotos();
    eq(lockedOf('copyAllBtn'), false, '전 컷을 직접 고치면 일괄 복사도 열림');
  });

  await run('AI 분석 완료(aiAnalyzed) — 세 버튼 모두 정상 복사·Flow 열기 + 잠금 해제 표시', async function(){
    sixPhotos(['a1', 'a2', 'a3', 'a4']); resetSpy();
    aiAnalyzed = true; renderPhotos();
    has(gateHint(), '✅ AI 분석 완료', '해제 안내문');
    eq(lockedOf('copyAllBtn'), false, '잠금 해제');
    eq(ariaOf('copyAllBtn'), 'false', 'aria-disabled=false');
    const ret = copyAllCutPromptsAndFlow({ preventDefault(){ __prevented++; } });
    await __drain();
    eq(ret, true, '<a> 새 탭 유지');
    eq(__prevented, 0, 'preventDefault 없음');
    has(__clipped[0], '[컷 1] a1', '1~N컷 복사');
    has(__clipped[0], '[컷 4] a4', '마지막 컷까지');
    resetSpy();
    eq(copyCutPrompt(2), true, '개별 컷 복사');
    await __drain();
    eq(__clipped[0], 'a3', '3컷 문장');
    resetSpy();
    copyAllCutPrompts();
    await __drain();
    eq(__clipped.length, 1, '전체 복사 동작');
    has(document.getElementById('toast').textContent, '4컷 프롬프트를 한 번에 복사했습니다', '복사 토스트');
  });

  await run('사진을 더 넣거나 전체 비우면 다시 잠금 (프롬프트가 기본값으로 돌아가므로)', async function(){
    sixPhotos(['b1', 'b2']); resetSpy();
    aiAnalyzed = true; renderPhotos();
    eq(lockedOf('copyAllBtn'), false, '분석 후 해제');
    await loadPhotos([{ type:'image/jpeg', name:'extra.jpg' }]);
    eq(aiAnalyzed, false, '사진 추가 → aiAnalyzed 리셋');
    eq(lockedOf('copyAllBtn'), true, '다시 잠금');
    eq(photos.length, 3, '사진 3장');
    aiAnalyzed = true; renderPhotos();
    clearPhotos();
    eq(aiAnalyzed, false, '전체 비우기 → 리셋');
    eq(lockedOf('copyAllBtn'), true, '빈 상태 잠금');
    no(document.getElementById('photoThumbs').innerHTML, 'class="pt', '썸네일 비움');
  });

  await run('사진 모드 AI 분석 성공 → aiAnalyzed=true · STEP 2 스크롤 · 복사 잠금 해제', async function(){
    sixPhotos(); resetSpy();
    localStorage.setItem('pickle_gemini_api_key', 'KEY');
    const aiObj = {
      clip_start:0, clip_end:16, badge:'B', hook1:'[a]b', hook2:'c', speaker:'s', source:'x',
      hook_type:'질문형', captions:[{ start:0, end:16, lines:['1','2'] }],
      cuts:[{ prompt_en:'AI cut one' }, { prompt_en:'AI cut two' }, { prompt_en:'AI cut three' }, { prompt_en:'AI cut four' }]
    };
    const body = { candidates:[{ content:{ parts:[{ text: JSON.stringify(aiObj) }] } }] };
    globalThis.fetch = function(){
      return Promise.resolve({ ok:true, status:200, statusText:'OK', text: function(){
        return Promise.resolve(JSON.stringify(body));
      } });
    };
    await analyzeVideo();
    eq(aiAnalyzed, true, '분석 완료 → 게이트 해제');
    eq(photos[0].promptEn, 'AI cut one', '1컷 AI 프롬프트 반영');
    eq(lockedOf('copyAllBtn'), false, '일괄 버튼 해제');
    has(gateHint(), '✅ AI 분석 완료', '해제 안내문');
    eq(__scrolled.length > 0 && __scrolled[0][0], 'photoFlowArea', 'STEP 2 로 스크롤');
    eq(__scrolled[0] ? __scrolled[0][1] : null, 'smooth', '부드럽게');
    has(document.getElementById('toast').textContent, '프롬프트·훅 생성 완료', '완료 토스트');
    resetSpy();
    eq(copyCutPrompt(1), true, '해제 후 컷 복사 동작');
    await __drain();
    eq(__clipped[0], 'AI cut two', 'AI 가 뽑은 문장 복사');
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

# 비동기 테스트 드레인 (마이크로태스크 실행 — quickjs 는 수동으로 돌려야 한다)
jobs = 0
while jobs < 20000:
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

# ── 마크업·DOM 순서 검증 (HTML 소스 그대로) ──
photo_block = re.search(r'<div id="photoBlock".*?</div>\s*<div class="grid2 field"', html, re.S)
photo_block = photo_block.group(0) if photo_block else ''
ai_idx = html.index('id="aiBtn"')
flow_idx = html.index('id="photoFlowArea"')
cut_idx = html.index('id="photoCuts"')
thumbs_idx = html.index('id="photoThumbs"')
bar_idx = html.index('<div class="flowbar">')
aff_idx = html.index('id="affBox"')
guide = re.search(r'<div class="card guide">(.*?)</div>\s*</section>', html, re.S).group(1)
checks = [
    ('STEP 2 카드가 AI 분석 버튼 아래', flow_idx > ai_idx),
    ('Flow 일괄 바가 AI 분석 버튼 아래', bar_idx > ai_idx),
    ('컷 카드(#photoCuts)가 AI 분석 버튼 아래', cut_idx > ai_idx),
    ('사진 썸네일 바가 AI 분석 버튼 위(사진 목록 안)', thumbs_idx < ai_idx),
    ('사진 목록(#photoBlock)에 Flow 일괄 바·컷 카드 없음', 'class="flowbar"' not in photo_block and 'id="photoCuts"' not in photo_block),
    # v3.9.16: 광고 띠를 STEP 1(AI 분석 버튼)과 STEP 2 사이로 옮겼다 — AI 버튼 < 광고 < STEP 2
    ('v3.9.16 광고(affBox)는 AI 분석 버튼과 STEP 2 사이', ai_idx < aff_idx < flow_idx),
    ('잠금 안내문 기본 문구', 'id="flowGateHint"' in html and 'AI로 Flow 프롬프트 · 훅 자동 생성' in html),
    ('STEP 2 오른쪽 [2. 미리보기·저장] 바로가기', 'onclick="switchTab(1)"' in html and '2. 미리보기·저장 →' in html),
    ('게이트 함수', 'function flowGateOpen' in html and 'function refreshFlowGate' in html and 'function blockFlowCopy' in html),
    ('분석 전 잠금 문구', "const FLOW_GATE_MSG = \"⚠️ 먼저 위에서 '✨ AI로 Flow 프롬프트 · 훅 자동 생성'을 눌러 내용에 맞는 프롬프트를 뽑아주세요\"" in html),
    ('사진 모드 완료 토스트', '✅ 프롬프트·훅 생성 완료! Flow로 영상을 바꾸거나 바로 [2. 미리보기·저장]으로 가세요' in html),
    ('사진 모드는 자동 탭 전환 안 함(분기)', 'isPhotoMode' in html and 'scrollToFlowArea' in html),
    ('사용설명서에 새 순서 안내', '사진 모드 순서' in guide and 'AI 분석 전에는 복사·Flow 열기 버튼이 잠깁니다' in guide),
    ('잠금 CSS', '.mini.locked' in html and '.gatehint' in html and '.thumbbar' in html),
]
markup_fail = 0
for name, ok in checks:
    print(('PASS ' if ok else 'FAIL ') + '[markup] ' + name)
    if not ok:
        markup_fail += 1

sys.exit(0 if (not fail_n and markup_fail == 0 and finished) else 1)
