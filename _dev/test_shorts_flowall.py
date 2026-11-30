import re, sys
import quickjs

# v3.9.9 전체 복사 & Flow 열기 로컬 검증 (quickjs · DOM 스텁은 test_shorts_3d.py 것을 그대로 재사용)
html_path = sys.argv[1] if len(sys.argv) > 1 else 'shorts.html'
html = open(html_path, encoding='utf-8').read()
scripts = re.findall(r'<script[^>]*>(.*?)</script>', html, re.S)
assert len(scripts) == 1, len(scripts)
src = scripts[0]

stub = re.search(r"stub = r'''(.*?)'''", open('_dev/test_shorts_3d.py', encoding='utf-8').read(), re.S).group(1)

tests = r'''
function T(name, fn){ try { fn(); print('PASS ' + name); } catch(e){ print('FAIL ' + name + ' :: ' + (e && e.message || e)); } }
function eq(a, b, msg){ if (a !== b) throw new Error((msg || '') + ' expected ' + b + ' got ' + a); }
function has(s, k, msg){ if (String(s).indexOf(k) < 0) throw new Error((msg || '누락') + ': ' + k); }
function no(s, k, msg){ if (String(s).indexOf(k) >= 0) throw new Error((msg || '있으면 안 됨') + ': ' + k); }
function photo(seed, prompt){
  photos.push({ img:{ naturalWidth:900, naturalHeight:1200 }, dir: seed%2?-1:1, dir2: seed%3===2?1:-1,
                url:'blob:p'+seed, promptEn: prompt, video:null });
}
// 복사 경로만 동기 thenable로 바꿔 함수 로직을 검사 (실제 클립보드는 실브라우저에서 검증)
let __copied = null;
globalThis.copyText = function(t){
  __copied = t;
  return { then(cb){ cb(true); return this; } };
};
function toastText(){ return document.getElementById('toast').textContent; }
function resetToast(){ document.getElementById('toast').textContent = ''; }

T('boot 무예외 · 전체 프롬프트 텍스트는 [컷 N] 번호로', function(){
  photos = [];
  eq(allCutPromptsText(), '', '사진 없으면 빈 문자열');
  photo(0, '  first shot  ');
  photo(1, '');
  const t = allCutPromptsText();
  has(t, '[컷 1] first shot', '1컷 번호·공백 정리');
  has(t, '[컷 2] ', '2컷 번호');
  no(t, '[컷 3]', '3컷 없음');
});

T('전체 복사 & Flow 열기 — 3컷 프롬프트를 한 번에 복사 + 토스트', function(){
  photos = [];
  photo(0, 'cut one prompt');
  photo(1, 'cut two prompt');
  photo(2, 'cut three prompt');
  aiAnalyzed = true;                  // v3.9.12: AI 분석 완료 후에만 Flow 복사가 열린다
  __copied = null; resetToast();
  const ret = copyAllCutPromptsAndFlow({});
  eq(ret, true, 'a 기본 동작 유지(true 반환)');
  has(__copied, '[컷 1] cut one prompt', '1컷');
  has(__copied, '[컷 2] cut two prompt', '2컷');
  has(__copied, '[컷 3] cut three prompt', '3컷');
  eq(__copied.split('[컷 ').length - 1, 3, '컷 수');
  eq(toastText(), '📋 1~3컷 전체 프롬프트 복사됨! Flow: 모델명 클릭 → Video → Video Frames → + Add start frame에 사진 → Ctrl+V', '토스트 문구');
  const st = document.getElementById('aiStatus').textContent;
  has(st, '1~3컷', '상태줄 컷 수');
  has(st, '가 새 탭', '상태줄 새 탭 안내');
});

T('전체 복사 & Flow 열기 — 사진 없으면 복사 없이 안내만', function(){
  photos = [];
  __copied = null; resetToast();
  document.getElementById('aiStatus').textContent = '';
  const ret = copyAllCutPromptsAndFlow({});
  eq(ret, true, '링크는 그대로 열려야 함');
  eq(__copied, null, '복사 시도 없음');
  eq(toastText(), '사진을 먼저 넣으면 전체 프롬프트가 복사됩니다', '안내 토스트');
  has(document.getElementById('aiStatus').textContent, '사진을 넣고 AI 분석', '상태줄 안내');
});

T('전체 복사 & Flow 열기 — 복사 실패 시 조용히 넘어가지 않음', function(){
  photos = []; photo(0, 'p');
  aiAnalyzed = true;                  // v3.9.12 게이트
  globalThis.copyText = function(t){ return { then(cb){ cb(false); return this; } }; };
  resetToast();
  copyAllCutPromptsAndFlow({});
  has(toastText(), '복사가 막혔어요', '실패 토스트');
  has(document.getElementById('aiStatus').textContent, '막혔습니다', '실패 상태줄');
  globalThis.copyText = function(t){ __copied = t; return { then(cb){ cb(true); return this; } }; };
});

T('기존 전체 복사 버튼 동작 유지', function(){
  photos = []; photo(0, 'a'); photo(1, 'b');
  aiAnalyzed = true;                  // v3.9.12 게이트
  __copied = null; resetToast();
  copyAllCutPrompts();
  has(__copied, '[컷 2] b', '전체 복사');
  has(toastText(), '한 번에 복사했습니다', '기존 토스트');
});

T('Flow 링크 파라미터 — window.open 없이 <a> 기본 동작', function(){
  let opened = 0;
  globalThis.window.open = function(){ opened++; return null; };
  photos = []; photo(0, 'p');
  aiAnalyzed = true;                  // v3.9.12 게이트
  copyAllCutPromptsAndFlow({});
  eq(opened, 0, 'window.open 호출 없음(팝업 차단 회피)');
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

log = []
try:
    n = ctx.eval('globalThis.__log.length')
    log = [ctx.eval(f'globalThis.__log[{i}]') for i in range(n)]
except Exception as e:
    print('log read fail', e)

for line in log:
    print(line)
pass_n = sum(1 for l in log if l.startswith('PASS'))
fail_n = [l for l in log if l.startswith('FAIL')]
print(f'-- {pass_n} PASS / {len(fail_n)} FAIL')

# ── 마크업 검증 (HTML 소스 그대로) ──
bar = re.search(r'<div class="flowbar">(.*?)</div>', html, re.S).group(1)
checks = [
    ('📋 전체 복사 버튼', 'id="copyAllBtn"' in bar and 'onclick="copyAllCutPrompts()"' in bar),
    ('🎬 전체 복사 & Flow 열기 링크', 'id="copyAllFlowBtn"' in bar and 'href="https://flow.google.com/" target="_blank" rel="noopener noreferrer" onclick="copyAllCutPromptsAndFlow(event)"' in bar),
    ('전체 복사 &amp; Flow 열기 라벨', '🎬 전체 복사 &amp; Flow 열기' in bar),
    ('영상 일괄 넣기는 아래 한 줄', 'class="mini act span2"' in bar),
    ('옛 라벨 제거', '전체 프롬프트 한 번에 복사' not in html),
    ('span2 CSS', '.flowbar .span2 { grid-column:1 / -1; }' in html),
    ('안내문 갱신', '🎬 전체 복사 &amp; Flow 열기' in re.search(r'<li><b>📋 전체 복사.*?</li>', html, re.S).group(0)),
]
markup_fail = 0
for name, ok in checks:
    print(('PASS ' if ok else 'FAIL ') + '[markup] ' + name)
    if not ok:
        markup_fail += 1

sys.exit(0 if (not fail_n and markup_fail == 0) else 1)
