import re, sys
import quickjs

# v3.9.11 검증 — 모바일에서 '전체 복사'가 안 되던 문제(비동기 Clipboard API + 새 탭 포커스 이동) 수정
#   ① 클릭 제스처 안에서 동기 execCommand('copy')를 먼저 → 성공하면 Clipboard API는 부르지 않음(중복·충돌 없음)
#   ② 동기 복사가 false 일 때만 navigator.clipboard.writeText
#   ③ [📄 전체 프롬프트 펼쳐서 보기] 토글 + 읽기 전용 textarea(누르면 전체 선택) · 복사 실패 시 자동 펼침
# DOM·캔버스 스텁은 test_shorts_3d.py 것을 재사용하고, 여기서 execCommand·clipboard·속성·포커스를 계측한다.
html_path = sys.argv[1] if len(sys.argv) > 1 else 'shorts.html'
html = open(html_path, encoding='utf-8').read()
scripts = re.findall(r'<script[^>]*>(.*?)</script>', html, re.S)
assert len(scripts) == 1, len(scripts)
src = scripts[0]

stub = re.search(r"stub = r'''(.*?)'''", open('_dev/test_shorts_3d.py', encoding='utf-8').read(), re.S).group(1)

prelude = r'''
/* ── 계측용 확장 스텁 (v3.9.11) ── */
globalThis.__cmdLog = [];        // execCommand 호출 기록
globalThis.__cmdText = [];       // execCommand 시점의 textarea 값 (= 실제 복사된 텍스트)
globalThis.__clipLog = [];       // navigator.clipboard.writeText 로 넘어간 텍스트
globalThis.__execOk = true;      // execCommand 반환값 제어
globalThis.__lastTa = null;      // 마지막으로 만든 textarea
globalThis.__focused = null;     // 마지막 focus 대상
globalThis.__selRange = null;    // 마지막 setSelectionRange
globalThis.__bodyChildren = [];  // body 에 붙은 임시 요소 추적

function __patchEl(el){
  if (!el || el.__patched) return el;
  el.__patched = true;
  el.__attrs = {};
  el.setAttribute = function(k, v){ this.__attrs[k] = String(v); };
  el.getAttribute = function(k){ return Object.prototype.hasOwnProperty.call(this.__attrs, k) ? this.__attrs[k] : null; };
  el.hasAttribute = function(k){ return Object.prototype.hasOwnProperty.call(this.__attrs, k); };
  el.removeAttribute = function(k){ delete this.__attrs[k]; };
  el.focus = function(){ globalThis.__focused = this; };
  el.select = function(){ globalThis.__selected = this; };
  el.setSelectionRange = function(a, b){ globalThis.__selRange = [a, b]; };
  el.parentNode = null;
  return el;
}
const __origCreate = document.createElement;
document.createElement = function(tag){
  const el = __patchEl(__origCreate.call(document, tag));
  if (String(tag).toLowerCase() === 'textarea') globalThis.__lastTa = el;
  return el;
};
const __origGetById = document.getElementById;
document.getElementById = function(id){ return __patchEl(__origGetById.call(document, id)); };

globalThis.document.body = {
  appendChild(el){ __bodyChildren.push(el); el.parentNode = this; return el; },
  removeChild(el){ const i = __bodyChildren.indexOf(el); if (i >= 0) __bodyChildren.splice(i, 1); el.parentNode = null; return el; }
};
globalThis.document.activeElement = null;
globalThis.__selApi = { rangeCount: 0, removeAllRanges(){ globalThis.__selCleared = (globalThis.__selCleared || 0) + 1; }, addRange(){}, getRangeAt(){ return {}; } };
globalThis.document.getSelection = function(){ return globalThis.__selApi; };
document.execCommand = function(cmd){
  __cmdLog.push(String(cmd));
  __cmdText.push(globalThis.__lastTa ? String(globalThis.__lastTa.value) : null);
  return globalThis.__execOk === true;
};
globalThis.navigator.clipboard.writeText = function(t){
  __clipLog.push(String(t));
  return globalThis.__clipOk === false ? Promise.reject(new Error('NotAllowedError')) : Promise.resolve();
};
globalThis.__clipOk = true;
// 마크업의 초기 속성·라벨을 스텁에 반영 (실브라우저 DOM 과 동일한 초기 상태)
globalThis.document.getElementById('promptRevealBox').setAttribute('hidden', '');
globalThis.document.getElementById('promptRevealTa').setAttribute('readonly', '');
globalThis.document.getElementById('promptRevealBtn').textContent = '📄 전체 프롬프트 펼쳐서 보기';
'''

tests = r'''
function T(name, fn){ try { fn(); print('PASS ' + name); } catch(e){ print('FAIL ' + name + ' :: ' + (e && e.message || e)); } }
function eq(a, b, msg){ if (a !== b) throw new Error((msg || '') + ' expected ' + b + ' got ' + a); }
function has(s, k, msg){ if (String(s).indexOf(k) < 0) throw new Error((msg || '누락') + ': ' + k); }
function no(s, k, msg){ if (String(s).indexOf(k) >= 0) throw new Error((msg || '있으면 안 됨') + ': ' + k); }
async function run(name, fn){
  try { await fn(); print('PASS ' + name); }
  catch(e){ print('FAIL ' + name + ' :: ' + (e && e.message || e) + ' || ' + (e && e.stack || '')); }
}
const SIX = [
  'Photorealistic 4-second shot: slow cinematic push-in on this scene, natural daylight, subtle ambient motion, handheld feel, 9:16 vertical, no text, no logo, no camera cut.',
  'Photorealistic 4-second shot: gentle pan from left to right on this scene, natural daylight, subtle ambient motion (fabric, leaves, breathing), handheld feel, 9:16 vertical, no text, no logo, no camera cut.',
  'Photorealistic 4-second shot: slow tilt down with soft parallax on this scene, natural daylight, subtle ambient motion, handheld feel, 9:16 vertical, no text, no logo, no camera cut.',
  'Photorealistic 4-second shot: subtle pull-back revealing the surroundings on this scene, natural daylight, subtle ambient motion, handheld feel, 9:16 vertical, no text, no logo, no camera cut.',
  '  Photorealistic 4-second shot: slow cinematic push-in on the golf tee, morning light, 9:16 vertical, no text  ',
  ''
];
function sixPhotos(){
  photos = [];
  aiAnalyzed = true;                  // v3.9.12: 복사 게이트는 AI 분석 후에 열린다 (게이트 자체는 test_shorts_v3912.py)
  for (let i = 0; i < SIX.length; i++) {
    photos.push({ img:{ naturalWidth:900, naturalHeight:1200 }, dir: i%2?-1:1, dir2: i%3===2?1:-1,
                  url:'blob:p'+i, promptEn: SIX[i], video:null });
  }
}
function expectedText(){
  // allCutPromptsText() 와 같은 규칙(trim + [컷 N] + 빈 줄 두 개)로 기대값을 만든다
  return photos.map((p, i) => '[컷 ' + (i+1) + '] ' + String(p.promptEn || defaultCutPrompt(i)).trim()).join('\n\n');
}
async function drain(k){ for (let i = 0; i < (k || 8); i++) await Promise.resolve(); }
function resetSpy(){ __cmdLog = []; __cmdText = []; __clipLog = []; __lastTa = null; __execOk = true; __clipOk = true; __focused = null; __selRange = null; }
function revealOpen(){
  const box = document.getElementById('promptRevealBox');
  return !box.hasAttribute('hidden');
}

T('boot — 펼치기 박스는 처음에 닫혀 있고 버튼 라벨은 펼쳐서 보기', function(){
  eq(revealOpen(), false, '초기 닫힘');
  eq(document.getElementById('promptRevealBtn').textContent, '📄 전체 프롬프트 펼쳐서 보기', '라벨');
});

(async function(){
  await run('copyText — 6컷: 동기 execCommand 먼저 · 텍스트 누락/깨짐 없음 · Clipboard API 미호출(중복 없음)', async function(){
    sixPhotos(); resetSpy();
    document.activeElement = document.getElementById('batchVideoInput');
    const text = allCutPromptsText();
    const exp = expectedText();
    eq(text, exp, 'allCutPromptsText = 기대값');
    eq(text.split('[컷 ').length - 1, 6, '컷 6개 모두 포함');
    for (let i = 1; i <= 6; i++) eq(text.split('[컷 ' + i + ']').length - 1, 1, '컷 ' + i + ' 정확히 1회');
    const ok = await copyText(text);
    eq(ok, true, '복사 성공');
    eq(__cmdLog.length, 1, 'execCommand 1회');
    eq(__cmdLog[0], 'copy', '명령은 copy');
    eq(__cmdText[0], exp, 'execCommand 로 넘어간 텍스트 = 전체 6컷 원문');
    eq(__clipLog.length, 0, '동기 성공 시 Clipboard API 미호출');
    eq(__bodyChildren.length, 0, '임시 textarea 는 바로 제거');
    eq(__selRange[0], 0, '선택 시작 0');
    eq(__selRange[1], exp.length, '선택 끝 = 전체 길이');
    const ta = __lastTa;
    eq(ta.getAttribute('readonly'), '', 'readonly 지정');
    eq(ta.getAttribute('aria-hidden'), 'true', 'aria-hidden');
    has(ta.style.cssText, 'font-size:16px', 'iOS 자동 줌 방지 16px');
    has(ta.style.cssText, 'position:fixed', 'fixed');
    has(ta.style.cssText, 'opacity:0.01', '완전 투명 대신 0.01(모바일 복사 허용)');
    no(ta.style.cssText, '-9999px', '화면 밖 배치 제거');
    eq(__focused && __focused.id, 'batchVideoInput', '원래 포커스 복원');
    eq(__selCleared >= 1, true, '기존 선택 복원 처리');
  });

  await run('copyText — 동기 복사가 false 일 때만 Clipboard API 사용', async function(){
    sixPhotos(); resetSpy(); __execOk = false;
    const exp = expectedText();
    const ok = await copyText(allCutPromptsText());
    eq(ok, true, 'Clipboard API 성공');
    eq(__cmdLog.length, 1, 'execCommand 1회 시도');
    eq(__clipLog.length, 1, 'Clipboard API 1회');
    eq(__clipLog[0], exp, 'Clipboard 로 넘어간 텍스트 = 전체 6컷 원문');
  });

  await run('copyText — 둘 다 막히면 false (조용히 성공하지 않음)', async function(){
    sixPhotos(); resetSpy(); __execOk = false; __clipOk = false;
    const ok = await copyText(allCutPromptsText());
    eq(ok, false, '실패 반환');
    eq(__clipLog.length, 1, 'Clipboard 시도 1회');
  });

  await run('전체 복사 & Flow 열기 — 반환 전에 이미 클립보드에 6컷이 들어가 있음(새 탭 포커스 이동 전)', async function(){
    sixPhotos(); resetSpy();
    document.getElementById('toast').textContent = '';
    document.getElementById('aiStatus').textContent = '';
    const exp = expectedText();
    const ret = copyAllCutPromptsAndFlow({});           // <a> 기본 동작 유지용 true
    eq(ret, true, '<a> 새 탭 계속 열림');
    // await 하기 전(동기 시점)에 이미 복사가 끝나 있어야 모바일에서 성공한다
    eq(__cmdLog.length, 1, '동기 시점에 execCommand 완료');
    eq(__cmdText[0], exp, '동기 시점 클립보드 텍스트 정확');
    eq(__lastTa.value, exp, 'textarea 값 정확');
    await drain();                                      // .then 콜백(토스트) 드레인
    has(document.getElementById('toast').textContent, '1~6컷 전체 프롬프트 복사됨!', '성공 토스트');
    has(document.getElementById('aiStatus').textContent, '1~6컷', '상태줄 컷 수');
    eq(__clipLog.length, 0, '중복 Clipboard 호출 없음');
    eq(document.getElementById('promptRevealTa').value, exp, '펼치기 박스도 6컷 전체');
  });

  await run('전체 복사(버튼) — 6컷 정확 + 펼치기 박스 갱신', async function(){
    sixPhotos(); resetSpy();
    document.getElementById('toast').textContent = '';
    renderPhotos();
    const exp = expectedText();
    eq(document.getElementById('promptRevealTa').value, exp, 'renderPhotos 후 박스 = 6컷');
    copyAllCutPrompts();
    eq(__cmdText[0], exp, '버튼 클릭 동기 복사 텍스트');
    await drain();
    has(document.getElementById('toast').textContent, '6컷 프롬프트를 한 번에 복사했습니다', '토스트');
  });

  await run('개별 컷 복사 — 그 컷 프롬프트만 정확히(다른 컷 섞이지 않음)', async function(){
    sixPhotos(); resetSpy();
    document.getElementById('toast').textContent = '';
    copyCutPrompt(2);
    eq(__cmdText[0], SIX[2].trim(), '3컷 프롬프트 = trim 된 원문');
    no(__cmdText[0], '[컷', '개별 복사에는 번호 없음');
    no(__cmdText[0], SIX[1].trim(), '2컷 안 섞임');
    await drain();
    has(document.getElementById('toast').textContent, '복사됨! Flow', '개별 토스트');
    has(document.getElementById('aiStatus').textContent, '컷 3 프롬프트를 복사', '상태줄');
  });

  await run('개별 컷 복사 — 1컷·6컷 경계도 정확', async function(){
    sixPhotos();
    resetSpy(); copyCutPrompt(0); eq(__cmdText[0], SIX[0].trim(), '1컷');
    resetSpy(); copyCutPrompt(5); eq(__cmdText[0], defaultCutPrompt(5).trim(), '6컷(빈 프롬프트 → 기본 문형)');
  });

  await run('펼치기 박스 — 토글 열기/닫기 · 누르면 전체 선택 · 버튼 라벨/aria', async function(){
    sixPhotos(); resetSpy(); renderPhotos();
    const exp = expectedText();
    eq(togglePromptReveal(), true, '열림');
    eq(revealOpen(), true, 'hidden 제거');
    eq(document.getElementById('promptRevealBtn').textContent, '📄 전체 프롬프트 접기', '라벨 접기');
    eq(document.getElementById('promptRevealBtn').getAttribute('aria-expanded'), 'true', 'aria-expanded true');
    eq(document.getElementById('promptRevealTa').value, exp, '6컷 전체 값');
    eq(document.getElementById('promptRevealTa').getAttribute('readonly'), '', '박스는 읽기 전용');
    selectRevealText(document.getElementById('promptRevealTa'));
    eq(__selRange[0], 0, '전체 선택 시작');
    eq(__selRange[1], exp.length, '전체 선택 끝');
    eq(togglePromptReveal(), false, '닫힘');
    eq(revealOpen(), false, 'hidden 복원');
    eq(document.getElementById('promptRevealBtn').getAttribute('aria-expanded'), 'false', 'aria-expanded false');
    eq(togglePromptReveal(true), true, '강제 열기(force)');
    eq(revealOpen(), true, '강제 열림');
    togglePromptReveal(false);
  });

  await run('복사 실패 → 박스가 자동으로 펼쳐지고 6컷이 그대로 보임', async function(){
    sixPhotos(); resetSpy(); __execOk = false; __clipOk = false;
    togglePromptReveal(false);
    document.getElementById('toast').textContent = '';
    copyAllCutPrompts();
    await drain();
    eq(__clipLog.length, 1, 'Clipboard 시도');
    eq(revealOpen(), true, '자동 펼침');
    eq(document.getElementById('promptRevealTa').value, expectedText(), '박스에 6컷 전체');
    has(document.getElementById('toast').textContent, '복사가 막혔어요', '실패 토스트');
    has(document.getElementById('aiStatus').textContent, '막혔습니다', '실패 상태줄');
    togglePromptReveal(false);
  });

  await run('컷 프롬프트를 고치면 펼치기 박스도 즉시 반영', async function(){
    sixPhotos(); renderPhotos(); resetSpy();
    setPrompt(1, 'edited prompt for cut two');
    has(document.getElementById('promptRevealTa').value, '[컷 2] edited prompt for cut two', '박스 갱신');
    resetSpy();
    copyAllCutPrompts();
    has(__cmdText[0], '[컷 2] edited prompt for cut two', '복사에도 반영');
    await drain();
  });

  await run('사진 없음 — 펼치기 박스는 비고, 링크는 안내만', async function(){
    photos = []; resetSpy(); renderPhotos();
    eq(document.getElementById('promptRevealTa').value, '', '빈 박스');
    has(document.getElementById('promptRevealTa').placeholder, '사진을 넣으면', '플레이스홀더');
    document.getElementById('toast').textContent = '';
    eq(copyAllCutPromptsAndFlow({}), true, '링크 유지');
    eq(__cmdLog.length, 0, '복사 시도 없음');
    has(document.getElementById('toast').textContent, '사진을 먼저 넣으면', '안내 토스트');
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
    log = [str(ctx.eval(f'globalThis.__log[{i}]')) for i in range(n)]
    log = [l for l in log if l != 'None']
except Exception as e:
    print('log read fail', e)

for line in log:
    print(line)
pass_n = sum(1 for l in log if l.startswith('PASS'))
fail_n = [l for l in log if l.startswith('FAIL')]
finished = bool(ctx.get('__done'))
print(f'-- {pass_n} PASS / {len(fail_n)} FAIL / async {"END" if finished else "MISSING"}')

# ── 마크업·코드 검증 (HTML 소스 그대로) ──
bar = re.search(r'<div class="flowbar">(.*?)</div>', html, re.S).group(1)
box = re.search(r'<div class="revealbox" id="promptRevealBox".*?</textarea>', html, re.S)
box = box.group(0) if box else ''
guide = re.search(r'<div class="card guide">(.*?)</div>\s*</section>', html, re.S).group(1)
checks = [
    ('펼치기 버튼이 일괄 작업 바 안에', 'id="promptRevealBtn"' in bar and '📄 전체 프롬프트 펼쳐서 보기' in bar),
    ('펼치기 버튼은 aria-expanded/controls', 'aria-expanded="false"' in bar and 'aria-controls="promptRevealBox"' in bar),
    ('읽기 전용 textarea + 기본 hidden', 'id="promptRevealTa"' in box and 'readonly' in box and 'hidden' in box),
    ('누르면 전체 선택(onclick/onfocus)', 'onclick="selectRevealText(this)"' in box and 'onfocus="selectRevealText(this)"' in box),
    ('박스 안내문', '길게 눌러 전체 선택 → 복사' in html),
    ('revealbox CSS', '.revealbox' in html and '.revealbox[hidden] { display:none !important; }' in html),
    ('동기 복사 우선 주석', 'v3.9.11' in html and '동기 execCommand 복사를 먼저' in html),
    ('옛 화면 밖 textarea 제거', "'-1000px'" not in html and '-9999px;' not in html),
    ('fallbackCopy 는 한 번만 정의', html.count('function fallbackCopy(') == 1),
    ('copyText 안 fallbackCopy 1회 호출', re.search(r'function copyText\(t\)\s*\{(.*?)\n\}', html, re.S).group(1).count('fallbackCopy(') == 1),
    ('Clipboard API 는 동기 실패 뒤에만', re.search(r'function copyText\(t\)\s*\{(.*?)\n\}', html, re.S).group(1).find('fallbackCopy(text)') <
        re.search(r'function copyText\(t\)\s*\{(.*?)\n\}', html, re.S).group(1).find('clipboard.writeText')),
    ('preventScroll 사용', 'preventScroll: true' in html),
    ('copyText 는 Promise 반환 유지', 'Promise.resolve(true)' in html and 'Promise.resolve(false)' in html),
    ('실패 시 자동 펼침 3곳', html.count('togglePromptReveal(true)') >= 3),
    ('사용설명서에 펼치기 박스 안내', '📄 전체 프롬프트 펼쳐서 보기' in guide),
    ('버전 v3.9.11 (index·README)', 'v3.9.11' in open('index.html', encoding='utf-8').read() and 'v3.9.11' in open('README.md', encoding='utf-8').read()),
]
markup_fail = 0
for name, ok in checks:
    print(('PASS ' if ok else 'FAIL ') + '[markup] ' + name)
    if not ok:
        markup_fail += 1

sys.exit(0 if (not fail_n and markup_fail == 0 and finished) else 1)
