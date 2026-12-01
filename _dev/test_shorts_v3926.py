import re, sys, os
import quickjs

# v3.9.26 쇼츠 구독 한 줄(2026-12-01 시영 님 확정 · 정본 1-39) 로컬 검증
#  - 고정댓글 칸 아래 🔔 구독 한 줄 기본값 · 📋 복사 = 질문 + 구독 한 줄
#  - 마지막 컷 하단 바가 마지막 1초에 구독 한 줄로 바뀜 (비우면 구독 멘트 0건)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
html = open(sys.argv[1] if len(sys.argv) > 1 else 'shorts.html', encoding='utf-8').read()
scripts = re.findall(r'<script[^>]*>(.*?)</script>', html, re.S)
assert len(scripts) == 1, len(scripts)
src = scripts[0]

# 기존 3D 테스트의 DOM·캔버스 스텁을 그대로 재사용한다(중복 정의 방지)
base = open('_dev/test_shorts_3d.py', encoding='utf-8').read()
stub = base.split("stub = r'''", 1)[1].split("\n'''", 1)[0]

tests = r'''
function T(name, fn){ try { fn(); print('PASS ' + name); } catch(e){ print('FAIL ' + name + ' :: ' + (e && e.message || e)); } }
function eq(a, b, msg){ if (a !== b) throw new Error((msg || '') + ' expected ' + b + ' got ' + a); }
function ok(v, msg){ if (!v) throw new Error(msg || 'false'); }
function has(s, k, msg){ if (String(s).indexOf(k) < 0) throw new Error((msg || '누락') + ': ' + k); }
function no(s, k, msg){ if (String(s).indexOf(k) >= 0) throw new Error((msg || '있으면 안 됨') + ': ' + k); }
function texts(){ return (__draw || []).filter(d => d.op === 'fillText').map(d => d.a); }
function findText(sub){ return texts().filter(t => String(t[0]).indexOf(sub) >= 0); }
function photo(seed){
  photos.push({ img:{ naturalWidth:900, naturalHeight:1200 }, dir: seed%2?-1:1, dir2: seed%3===2?1:-1,
                url:'blob:p'+seed, promptEn: defaultCutPrompt(0), video:null });
}
function frame(t){ __draw.length = 0; drawFrame(t); return texts(); }
const SUB = '다음 편은 구독해서 받아보세요';
const PIN = '여러분 동반자는 몇 번? 댓글로 알려주세요!';

T('📋 고정댓글 복사 — 구독 한 줄이 비면 질문만 복사', function(){
  let got = null;
  navigator.clipboard.writeText = function(t){ got = t; return { then(f){ f && f(); return this; }, catch(){ return this; } }; };
  document.getElementById('pinnedComment').value = PIN;
  document.getElementById('subLine').value = '';
  copyPinned();
  eq(got, PIN, '질문만');
  document.getElementById('pinnedComment').value = ''; document.getElementById('subLine').value = 'x';
  got = null; copyPinned();
  eq(got, 'x', '질문이 비어도 구독 한 줄은 나온다');
});

T('📋 고정댓글 복사 = 질문 + 구독 한 줄', function(){
  let got = null;
  navigator.clipboard.writeText = function(t){ got = t; return { then(f){ f && f(); return this; }, catch(){ return this; } }; };
  document.getElementById('pinnedComment').value = PIN;
  document.getElementById('subLine').value = SUB;
  copyPinned();
  ok(got !== null, '복사 호출됨');
  has(got, PIN, '질문 포함');
  has(got, SUB, '구독 한 줄 포함');
  eq(got.split('\n').length, 2, '두 줄(질문 + 구독 한 줄)');
});

T('마지막 컷 바 — 끝부분은 질문, 마지막 1초는 구독 한 줄', function(){
  apply3DPreset(); photos = [];
  for (let i = 0; i < 4; i++) photo(i);
  document.getElementById('clipEnd').value = '25.0';
  document.getElementById('pinnedComment').value = PIN;
  document.getElementById('subLine').value = SUB;
  renderPhotos(); renderBeats();
  frame(20.2); eq(findText('동반자').length + findText('구독').length, 0, '마지막 슬롯 초반 숨김');
  frame(23.0); eq(findText('동반자').length, 1, '끝부분 = 질문 바'); eq(findText('받아보세요').length, 0, '아직 구독 아님');
  frame(24.5); eq(findText('받아보세요').length, 1, '마지막 1초 = 구독 한 줄'); eq(findText('동반자').length, 0, '질문으로 되돌아가지 않음');
  frame(16.0); eq(findText('동반자').length + findText('받아보세요').length, 0, '중간 컷에는 안 붙음');
});

T('구독 한 줄을 비우면 구독 멘트 0건(질문 바만)', function(){
  apply3DPreset(); photos = [];
  for (let i = 0; i < 4; i++) photo(i);
  document.getElementById('clipEnd').value = '25.0';
  document.getElementById('pinnedComment').value = PIN;
  document.getElementById('subLine').value = '';
  renderPhotos(); renderBeats();
  frame(24.5); eq(findText('동반자').length, 1, '질문 바 유지'); eq(findText('받아보세요').length, 0, '구독 멘트 0건');
});

T('본문·자막에는 구독 문구를 넣지 않는다(기본 진행 3D)', function(){
  apply3DPreset(); photos = [];
  for (let i = 0; i < 4; i++) photo(i);
  document.getElementById('clipEnd').value = '25.0';
  renderPhotos(); renderBeats();
  const caps = JSON.stringify(JSON.parse(document.getElementById('captionsJson').value));
  no(caps, '구독', '자막에 구독 멘트 없음');
  no(caps, '좋아요', '자막에 좋아요 멘트 없음');
});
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
try:
    n = ctx.eval('globalThis.__log.length')
    for i in range(n):
        print(ctx.eval('globalThis.__log[%d]' % i))
except Exception as e:
    print('log read fail', e)

# ── 정적 마크업·문서 검사 ──
markup = []
if 'id="subLine"' not in html:
    markup.append('FAIL [markup] #subLine 입력칸 없음')
if 'value="다음 편은 구독해서 받아보세요"' not in html:
    markup.append('FAIL [markup] subLine 기본값 없음')
if '구독·좋아요 눌러주세요"는 길게 넣지 않습니다' not in html:
    markup.append('FAIL [markup] 본문 구독 멘트 금지 안내 없음')
if '구독 유도 한 줄(v3.9.26' not in html:
    markup.append('FAIL [markup] 사용법 모델 구독 유도 항목 없음')
if 'local >= slot - 1.0' not in html:
    markup.append('FAIL [markup] 마지막 1초 전환 코드 없음')
if not markup:
    print('PASS [markup] #subLine · 기본값 · 안내 · 마지막 1초 전환')
else:
    print('\n'.join(markup))
print('-- markup %d FAIL' % len(markup))
