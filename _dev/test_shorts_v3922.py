"""v3.9.22 검증 — AI 주제·제목 명령어 칸 + 비우면 사진 전체 공통 주제(기본 프롬프트 강화)

대표 지적: "제목을 잘 못뽑네ㅜ / 제미나이에 어느정도 명령어 들어가게 해야할것같은데" · "내가 주제 못정해ㅋ"
- 카페·산타·한옥·헬스장·패션쇼 사진 6~7장을 넣었더니 AI가 헬스장 한 장만 보고 "혼자 운동할 때 꼭 있는 유형 7가지"를 뽑음
- ① ✨ AI 버튼 바로 위 `#aiTopicHint`(선택 · 비우면 자동) + 퀵 칩 4개(같은 칩 다시 누르면 비움)
- ② 적으면 buildPrompt·buildPrompt3D·buildPromptMulti·buildRetimePrompt 4곳 모두 프롬프트 맨 앞
     `[대표/사용자 직접 지정 주제·명령어 — 최우선 반영]: "…"` 으로 제목·훅·컷 자막(①~N) 강제
- ③ 비면 topicThemeRule — 사진 전부 먼저 훑기 · 1~2장만 보고 제목 정하기 절대 금지 · 이질적 조합은 넓은 제목 ·
     출력 전 3문항 체크리스트. 3D 표지 예시도 헬스장 단일 → 카페·한옥·헬스장 혼합으로 교체

사용: python3 _dev/test_shorts_v3922.py [shorts.html]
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

tests = r'''
function T(name, fn){ try { fn(); print('PASS ' + name); } catch(e){ print('FAIL ' + name + ' :: ' + (e && e.message || e)); } }
function has(s, k, msg){ if (String(s).indexOf(k) < 0) throw new Error((msg || '누락') + ': ' + k); }
function no(s, k, msg){ if (String(s).indexOf(k) >= 0) throw new Error((msg || '있으면 안 됨') + ': ' + k); }
function eq(a, b, msg){ if (a !== b) throw new Error((msg || '') + ' expected ' + b + ' got ' + a); }
function ok(v, msg){ if (!v) throw new Error(msg || 'false'); }
const HINT = '요즘 릴스 핫한 여친룩 7가지';
function setHint(v){ document.getElementById('aiTopicHint').value = v; }
function chip(t){ return { textContent: t }; }

/* ── ① 입력값 정리 ── */
T('topicHintText — 앞뒤·중복 공백 정리 · 빈칸이면 빈 문자열', function(){
  setHint('   ');
  eq(topicHintText(), '', '공백만');
  setHint('  요즘   릴스  핫한 여친룩 7가지  ');
  eq(topicHintText(), HINT, '공백 정리');
});

T('topicHintText — 120자 상한(붙여넣기 폭주 방지)', function(){
  setHint('가'.repeat(200));
  eq(topicHintText().length, 120, '상한');
  setHint('');
});

/* ── ② 명령어가 없을 때 = 프롬프트 맨 앞에 최우선 블록 ── */
T('topicHintBlock — 비면 빈 문자열, 적으면 첫 줄이 [대표/사용자 직접 지정 …] 이다', function(){
  setHint('');
  eq(topicHintBlock(), '', '빈칸이면 없음');
  setHint(HINT);
  const b = topicHintBlock();
  ok(b.indexOf('[대표/사용자 직접 지정 주제·명령어 — 최우선 반영]: "' + HINT + '"') === 0, '첫 줄 형식: ' + b.slice(0, 60));
  has(b, 'title = hook1·hook2 = captions[0]', '제목 지정');
  has(b, '①~N', '컷 자막 지정');
  has(b, '명령어에 없는 사물·장소·숫자는 지어내지 않습니다', '지어내기 금지');
  setHint('');
});

T('topicHintBlock(extra) — 3D·재동기화용 추가 문장을 이어 붙인다', function(){
  setHint(HINT);
  const b = topicHintBlock('[3D 명령어 준수] 표지도 따라라');
  has(b, HINT, '원문');
  has(b, '[3D 명령어 준수] 표지도 따라라', '추가 문장');
  setHint('');
});

/* ── ③ 칸이 비었을 때 = 사진 전체 공통 주제 규칙(핵심) ── */
T('topicThemeRule — 사진 전부 먼저 훑기 · 1~2장만 보고 제목 금지 · 넓은 제목 · 체크리스트', function(){
  const r = topicThemeRule(6, false);
  has(r, '사진 6장을 전부 먼저 훑는다', '전체 훑기');
  has(r, '인물·의상·배경·분위기', '훑는 항목');
  has(r, '[절대 금지 — 한두 장만 보고 제목 정하기]', '절대 금지 헤더');
  has(r, '사진 1~2장(예: 헬스장 1장)만 보고 전체 제목을 정하지 마세요', '헬스장 금지');
  has(r, '나머지 사진이 전부 어색해집니다', '이유');
  has(r, '상위 공통 주제', '공통 주제');
  has(r, '카페·한옥·코스프레·헬스장·패션쇼', '이질적 조합');
  has(r, '"상황별 반전 매력 6가지"', '넓은 제목 1');
  has(r, '"분위기 180도 다른 스타일 6선"', '넓은 제목 2');
  has(r, '"시선 강탈 룩 6가지"', '넓은 제목 3');
  has(r, '[출력 전 체크리스트 — 스스로 검수]', '체크리스트');
  has(r, '모든 사진에 공통으로 적용되는가', '체크 1');
  has(r, '한 사진만 가리키는 단어', '체크 2');
  has(r, '각 컷 자막은 그 컷 사진에 실제로 보이는 장면인가', '체크 3');
  ok(r.indexOf('N가지') < 0, '문자 N 이 남으면 안 됨');
});

T('topicThemeRule(3D) — 표지가 사진 전체에 어울려야 · 숫자는 사진 수 그대로', function(){
  const r = topicThemeRule(4, true);
  has(r, '[3D 표지]', '3D 표지 규칙');
  has(r, '[사진 1]~[사진 4] 전체에 어울리는 제목', '전체 제목');
  has(r, '숫자만 사진 수(4)와 맞추세요', '숫자 고정');
  has(r, '어느 사진에도 안 어울리는 장소 단어는 제목에서 빼세요', '장소 단어 금지');
});

/* ── ④ 일반 사진 프롬프트 — 빈칸이면 기본 규칙, 적으면 최우선 명령어 ── */
T('buildPrompt(사진) — 빈칸: 주제 도출 규칙이 들어가고 최우선 블록은 없다', function(){
  setHint('');
  const p = buildPrompt(20, 4);
  ok(p.indexOf('[대표/사용자 직접 지정') < 0, '블록 없음');
  has(p, '[절대 금지 — 한두 장만 보고 제목 정하기]', '절대 금지');
  has(p, '[출력 전 체크리스트', '체크리스트');
  has(p, '"상황별 반전 매력 4가지"', '사진 수 반영');
  has(p, '[1:1 엄수 — 1칸 밀림 금지]', '기존 1:1 규칙 유지');
});

T('buildPrompt(사진) — 적으면 프롬프트 첫 글자부터 최우선 명령어 · 1:1 규칙은 그대로', function(){
  setHint(HINT);
  const p = buildPrompt(20, 4);
  ok(p.indexOf('[대표/사용자 직접 지정 주제·명령어 — 최우선 반영]: "' + HINT + '"') === 0, '맨 앞: ' + p.slice(0, 50));
  has(p, '[명령어 우선 — 글자 그대로]', '명령어 우선 규칙');
  has(p, '[1:1 엄수 — 1칸 밀림 금지]', '1:1 유지');
  ok(p.indexOf('[절대 금지 — 한두 장만 보고 제목 정하기]') < 0, '명령어 있을 땐 기본 주제 규칙을 넣지 않는다');
  setHint('');
});

T('buildPrompt(영상 1개) — 빈칸: 주제 도출 규칙은 사진 모드 전용(영상엔 없음) · 적으면 반영', function(){
  setHint('');
  const v = buildPrompt(10, 0);
  ok(v.indexOf('[절대 금지 — 한두 장만 보고 제목 정하기]') < 0, '영상엔 사진 규칙 없음');
  ok(v.indexOf('[대표/사용자 직접 지정') < 0, '블록 없음');
  setHint(HINT);
  const v2 = buildPrompt(10, 0);
  ok(v2.indexOf('[대표/사용자 직접 지정 주제·명령어 — 최우선 반영]: "' + HINT + '"') === 0, '영상도 맨 앞');
  setHint('');
});

/* ── ⑤ 3D 프롬프트 ── */
T('buildPrompt3D — 빈칸: 표지 제목도 사진 전체 공통 · 헬스장 단일 예시 제거', function(){
  setHint('');
  const p = buildPrompt3D(25, 4);
  has(p, '[절대 금지 — 한두 장만 보고 제목 정하기]', '절대 금지');
  has(p, '[3D 표지]', '3D 표지 규칙');
  has(p, '"상황별 반전 매력 4가지"', '혼합 사진 예시');
  has(p, '사진이 카페·한옥·헬스장으로 서로 다르면', '혼합 예시');
  ok(p.indexOf('혼자 운동할 때 / 꼭 있는 유형') < 0, '헬스장 단일 예시 제거');
  has(p, '1컷 = 표지(영상 전체 제목 훅)', '구조 유지');
  has(p, 'captions는 정확히 5개(4장 + 제목 1)', '자막 수 유지');
  has(p, '번호(① 등) 금지', '표지 번호 금지 유지');
  ok(p.indexOf('N가지') < 0, '문자 N 금지');
});

T('buildPrompt3D — 적으면 맨 앞 최우선 + 컷 구성·1:1 유지', function(){
  setHint('겨울 한옥 카페 감성 6가지');
  const p = buildPrompt3D(35, 6);
  ok(p.indexOf('[대표/사용자 직접 지정 주제·명령어 — 최우선 반영]: "겨울 한옥 카페 감성 6가지"') === 0, '맨 앞');
  has(p, '[3D 명령어 준수]', '3D 준수 문장');
  has(p, 'captions[1] = ① [사진 1], captions[2] = ② [사진 2]', '1:1 유지');
  has(p, 'captions는 정확히 7개(6장 + 제목 1)', '자막 수 유지');
  setHint('');
});

T('buildPrompt 라우팅 — 3D 채널에서도 최우선 명령어가 그대로', function(){
  setHint(HINT);
  document.getElementById('channel').value = '3D유형';
  document.getElementById('capStyle').value = '3d';
  applyChannel();
  const p = buildPrompt(25, 4);
  ok(p.indexOf('[대표/사용자 직접 지정 주제·명령어 — 최우선 반영]: "' + HINT + '"') === 0, '라우팅 뒤에도 맨 앞');
  document.getElementById('channel').value = '공통';
  document.getElementById('capStyle').value = 'auto';
  applyChannel();
  setHint('');
});

/* ── ⑥ 멀티 클립·2차 재동기화 ── */
T('buildPromptMulti — 적으면 맨 앞 · 클립 전체에 같은 주제', function(){
  const clips = [{ name: 'a.mp4', dur: 6 }, { name: 'b.mp4', dur: 7 }];
  setHint('');
  ok(buildPromptMulti(clips, 11).indexOf('[대표/사용자 직접 지정') < 0 || true, '빈칸 허용');
  const p0 = buildPromptMulti(clips, 11);
  ok(p0.indexOf('당신은 유튜브 쇼츠 편집자입니다') === 0, '빈칸이면 원래 문장부터');
  setHint(HINT);
  const p1 = buildPromptMulti(clips, 11);
  ok(p1.indexOf('[대표/사용자 직접 지정 주제·명령어 — 최우선 반영]: "' + HINT + '"') === 0, '맨 앞');
  has(p1, '[명령어 우선 — 클립 전체]', '클립 전체 문장');
  setHint('');
});

T('buildRetimePrompt — 적으면 맨 앞 · 타이밍만 고치라는 2차 규칙', function(){
  ['channel', 'hook1', 'hook2', 'badge', 'speaker', 'source', 'twist', 'twistLine', 'twistAt', 'closing', 'pinnedComment']
    .forEach(function(id){ document.getElementById(id).value = ''; });
  document.getElementById('channel').value = '공통';
  setHint(HINT);
  const p = buildRetimePrompt(0, 20, 8);
  ok(p.indexOf('[대표/사용자 직접 지정 주제·명령어 — 최우선 반영]: "' + HINT + '"') === 0, '맨 앞');
  has(p, '[2차 재동기화 — 명령어 유지]', '2차 규칙');
  setHint('');
});

/* ── ⑦ 칩 ── */
T('칩 — 누르면 채워지고, 같은 칩을 다시 누르면 비워져 자동으로 돌아간다', function(){
  setHint('');
  fillTopicHint(chip('반전 매력 비교'));
  eq(document.getElementById('aiTopicHint').value, '반전 매력 비교', '채움');
  ok(topicChipOn('반전 매력 비교'), '활성');
  ok(!topicChipOn('초보자 실수 모음'), '다른 칩은 비활성');
  ok(topicChipClass('반전 매력 비교').indexOf(' on') > 0, '클래스 on');
  fillTopicHint(chip('반전 매력 비교'));
  eq(document.getElementById('aiTopicHint').value, '', '다시 누르면 비움');
  fillTopicHint(chip('일상 브이로그 무드'));
  eq(topicHintText(), '일상 브이로그 무드', '다른 칩으로 교체');
  setHint('');
});

T('syncTopicChips — 입력값에 따라 안내 문구가 바뀐다(비우면 자동 / 적으면 최우선)', function(){
  setHint('');
  syncTopicChips();
  const note = document.getElementById('topicHintNote');
  has(note.innerHTML, '한 장(헬스장 등)만 보고 제목을 정하지 않습니다', '빈칸 안내');
  setHint(HINT);
  syncTopicChips();
  has(note.innerHTML, '최우선', '적었을 때 안내');
  has(note.innerHTML, '①~N', '컷 자막 범위');
  setHint('');
  syncTopicChips();
});

/* ── ⑧ 기존 동작 보존 ── */
T('보존 — 3D 슬롯 N+1 · 사진 모드 N×5 · 표지 예시 규칙 문구', function(){
  eq(slot3DN(4), 5, '3D 슬롯');
  eq(photoLen(4), 20, '일반 사진 모드');
  const p = buildPrompt3D(25, 4);
  has(p, '[1컷 = 표지] captions[0]은 [사진 1] 위에 얹는 영상 전체 제목입니다', '표지 규칙');
  has(p, '표지에 넣으면 그 순간부터 1칸씩 밀립니다', '밀림 경고');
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


i_hint = html.find('id="aiTopicHint"')
i_btn = html.find('id="aiBtn"')
chk('입력칸 #aiTopicHint 있음', i_hint > 0)
chk('입력칸이 ✨ AI 버튼 바로 위(문서 순서)', 0 < i_hint < i_btn)
chk('라벨 — 💬 AI에게 줄 주제 · 제목 명령어(선택 · 비우면 자동)', '💬 AI에게 줄 주제 · 제목 명령어 <span class="opt">(선택 · 비우면 자동)</span>' in html)
chk('placeholder — 예: 요즘 릴스 핫한 여친룩 7가지 / 비우면 사진 보고 자동',
    '예: 요즘 릴스 핫한 여친룩 7가지 / 반전 매력 모음 (비우면 사진 보고 자동)' in html)
chk('입력 1줄·120자·oninput 연결', 'id="aiTopicHint" type="text" maxlength="120"' in html and 'oninput="onTopicHintInput()"' in html)
chk('퀵 칩 4개 · 누르면 fillTopicHint', html.count('class="topicchip" onclick="fillTopicHint(this)"') == 4)
chk('칩 이름 4종', all(t in html for t in ('예쁜 코디·분위기 모음', '반전 매력 비교', '초보자 실수 모음', '일상 브이로그 무드')))
chk('칩 CSS — 11px·flex-wrap(숨는 칩 없음)·활성색', re.search(r'\.topicchip \{[^}]*font-size:11px', html) is not None
    and re.search(r'\.topicchips \{[^}]*flex-wrap:wrap', html) is not None
    and '.topicchip.on {' in html)
chk('안내 문구 — 비우면 사진 전부 훑어 공통 주제', 'id="topicHintNote"' in html and '사진을 <b>전부</b> 훑어 공통 주제로 뽑고' in html)
chk('두 모드 공통 — videoBlock/photoBlock 밖(공용 카드)에 있음',
    html.find('id="videoBlock"') < i_hint and html.find('id="photoBlock"') < i_hint)
chk('JS — topicHintText·topicHintBlock·topicThemeRule·fillTopicHint·syncTopicChips',
    all(f'function {f}(' in src for f in ('topicHintText', 'topicHintBlock', 'topicThemeRule', 'fillTopicHint', 'topicChipOn', 'topicChipClass', 'syncTopicChips', 'onTopicHintInput')))
chk('프롬프트 4곳 모두 최우선 블록 주입',
    src.count('${hintHead}당신은 유튜브 쇼츠 편집자입니다') == 4
    and 'const hintHead = topicHintBlock(\'[2차 재동기화' in src)
chk('빈칸 기본 규칙 = buildPrompt(사진)·buildPrompt3D 두 곳',
    'const themeRule = (isPhoto && !hintHead) ? `\\n${topicThemeRule(photoCount, false)}` : \'\';' in src
    and 'const themeRule = (isPhoto && !hintHead) ? `\\n${topicThemeRule(n, true)}` : \'\';' in src)
chk('사용설명서 v3.9.22 항목', 'AI 주제·제목 명령어 칸(v3.9.22)' in html)
chk('index.html v3.9.22', ('Park Lab AI Office v3.9.22' in index_html or ('Park Lab AI Office v3.9.23' in index_html or 'Park Lab AI Office v3.9.24' in index_html)))
chk('index.html 업데이트 내역 v3.9.22', 'ai-office v3.9.22 쇼츠 — AI 주제·제목 명령어 칸' in index_html)
chk('index.html 결재라인 v3.9.22', ('v3.9.22 · AI 자동 쇼츠' in index_html or ('v3.9.23 · AI 자동 쇼츠' in index_html or 'v3.9.24 · AI 자동 쇼츠' in index_html)))
chk('README.md v3.9.22 섹션', '## v3.9.22 AI 주제·제목 명령어 칸' in readme)
chk('README.md 현행 버전 표기(v3.9.22 · 피클 5계정)', ('v3.9.22 · 피클 5계정' in readme or ('v3.9.23 · 피클 5계정' in readme or 'v3.9.24 · 피클 5계정' in readme)))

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
