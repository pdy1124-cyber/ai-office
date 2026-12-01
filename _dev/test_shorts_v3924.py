"""v3.9.24 검증 — ✍️ 직접 멘트(한 번에 통으로) · 3D 프리셋 칩 · 2번 탭 광고 · 📖 사용법 모달 · UI 심플화

대표 지시(원문):
  "내가 직접넣는창은 사진이 4장이면 내용에 제목 넣고 1. 어쩌고. 2.저쩌고 3. 그렇고4.전렇고
   이렇게 한번에 넣게하자 개별로못넣는다"

① 직접 멘트 = textarea 1개(#manualTa) + [✅ 멘트 적용] — 첫 줄(들)=제목 훅(hook1·hook2, 3D 표지 제목),
   '1. 2. 3. 4.'(줄바꿈·붙여쓰기 모두) · '1)' · '① ② ③' 을 정규식으로 나눠 captions[0..N] 에 자동 배분.
   개별 입력칸(컷마다 input)은 만들지 않는다 — 미세 조정은 하단 '📝 생성된 결과 · 세부 설정'의 자막 JSON.
② 3D 프리셋(#preset3dBtn)은 스타일 칩(.chip3d) — 큰 파란 AI 실행 버튼(.btn.p3d)과 구분.
③ #affBox2 = 2번 탭(#p1) 맨 위 제휴 광고 띠(1번 탭과 동기화) — 배너 ID 1060865/1060863 · 특가 4칩
   (아고다 a=A100710839) · 대가성 문구 그대로.
④ 상단 헤더 ⚙️ API 키 옆 📖 사용법 → #guideModal 모달(본문 #guideSrc 는 화면에서 숨김).
⑤ 글밥 다이어트 — 본문 장문 사용설명서·hint 축약, 결과 카드는 접힌 details.

사용: python3 _dev/test_shorts_v3924.py [shorts.html]
"""
import re
import sys
import json
import quickjs

html_path = sys.argv[1] if len(sys.argv) > 1 else 'shorts.html'
html = open(html_path, encoding='utf-8').read()
index_html = open('index.html', encoding='utf-8').read()
readme = open('README.md', encoding='utf-8').read()
scripts = re.findall(r'<script[^>]*>(.*?)</script>', html, re.S)
assert len(scripts) == 1, len(scripts)
src = scripts[0]
css = html[html.index('<style>'): html.index('</style>')]

pass_n = fail_n = 0


def chk(name, cond, detail=''):
    global pass_n, fail_n
    if cond:
        pass_n += 1
        print('PASS ' + name)
    else:
        fail_n += 1
        print('FAIL ' + name + ((' :: ' + str(detail)) if detail != '' else ''))


# ══ ① 마크업 — 직접 멘트는 '한 번에 통으로' 1개 창 ══
manual = re.search(r'<section class="manual" id="manualBox".*?</section>', html, re.S)
chk('[직접멘트] #manualBox 패널 있음', bool(manual))
box = manual.group(0) if manual else ''
chk('[직접멘트] 큰 입력창은 textarea 1개(#manualTa)', box.count('<textarea') == 1 and 'id="manualTa"' in box)
chk('[직접멘트] 컷마다 개별 입력칸 없음', 'setCutCaption' not in html and 'class="cc1"' not in html and 'manualCuts' not in html)
chk('[직접멘트] [✅ 멘트 적용] 버튼 → applyManualText()', 'onclick="applyManualText()"' in box and '✅ 멘트 적용' in box)
chk('[직접멘트] 제목 훅 입력칸 #hook1·#hook2 가 이 패널 안', 'id="hook1"' in box and 'id="hook2"' in box)
chk('[직접멘트] 배지 #badge 도 이 패널 안(상단에서 바로)', 'id="badge"' in box)
chk('[직접멘트] STEP 2 · 2번 탭 바로가기 버튼', 'onclick="goStep2()"' in box and 'switchTab(1)' in box)
chk('[직접멘트] 안내 1줄(#manualResult) — [단어] 강조 문구', 'id="manualResult"' in box and '[단어]' in box)
chk('[직접멘트] 1. 2. 3. 4. 붙여넣기 예시 placeholder', '1. 출발만 하려 하면' in box and '4. 뒷자리에서' in box)
i_manual = html.find('id="manualBox"')
i_topic = html.find('id="aiTopicHint"')
i_btn = html.find('id="aiBtn"')
chk('[직접멘트] 문서 순서 — 사진/영상 블록 < 직접 멘트 < AI 주제 < ✨ AI 버튼',
    html.find('id="photoBlock"') < i_manual < i_topic < i_btn)
chk('[직접멘트] 하단 세부 설정에서 개별 미세 조정 유지(자막 JSON)',
    'id="captionsJson"' in html and '📝 생성된 결과 · 세부 설정' in html)

# ══ ② 3D 프리셋 = 칩 (AI 실행 버튼과 구분) ══
chk('[3D] #preset3dBtn 은 .chip3d', 'class="chip3d" id="preset3dBtn"' in html)
chk('[3D] 큰 파란 버튼(.btn p3d) 제거', 'class="btn p3d" id="preset3dBtn"' not in html)
chk('[3D] 칩 옆 1줄 안내(스타일 틀 · AI와 별개)', '스타일 틀 · AI와 별개' in html)
chk('[3D] ✨ AI 버튼은 그대로 메인 .btn', 'class="btn" id="aiBtn"' in html)

# ══ ③ 2번 탭 광고 띠 ══
i_p1 = html.find('id="p1"')
i_aff2 = html.find('id="affBox2"')
chk('[광고] #affBox2 가 2번 탭(#p1) 안', 0 < i_p1 < i_aff2)
chk('[광고] 2번 탭 광고가 탭 맨 위(첫 카드보다 앞)', i_aff2 < html.find('<div class="card"', i_p1))
blk2 = html[i_aff2: html.find('<div class="card"', i_aff2)]
chk('[광고] 배너 ID 1060865(320×100) · 1060863(680×140)',
    'id=1060865' in blk2 and 'width="320" height="100"' in blk2 and
    'id=1060863' in blk2 and 'width="680" height="140"' in blk2)
chk('[광고] iframe ID 중복 없음(dynM2·dynP2)', 'id="dynM2"' in blk2 and 'id="dynP2"' in blk2 and 'id="dynM"' not in blk2)
tiles2 = re.findall(r'<a class="aff-tile"[^>]*>.*?</a>', blk2, re.S)
chk('[광고] 특가 4칩', len(tiles2) == 4, len(tiles2))
chk('[광고] 아고다 a=A100710839 유지', 'a=A100710839&amp;l=0000' in blk2)
chk('[광고] 쿠팡·네이버·알리 링크 유지',
    'https://link.coupang.com/a/i5P7IOoDNk' in blk2 and 'https://cshop.naver.com/gaekkul_shop' in blk2
    and 'https://s.click.aliexpress.com/e/_c4UG8Nfr' in blk2)
chk('[광고] 대가성 문구 원문 그대로',
    '이 페이지는 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.' in blk2
    and '아고다·링크프라이스 링크는 제휴마케팅이 포함된 광고로 커미션을 지급 받습니다.' in blk2)
chk('[광고] 1번 탭 #affBox 자리 그대로(AI 버튼 < 광고 < STEP 2)',
    html.index('id="aiStatus"') < html.index('id="affBox"') < html.index('class="flowstep"', html.index('id="affBox"')))
chk('[광고] fitDyn 이 두 띠를 모두 축소', "'affDyn2'" in src and "['dynM2', 320, 100]" in src and "['dynP2', 680, 140]" in src)
chk('[광고] 탭 전환 시 2번 탭 띠를 다시 맞춤(goTab)', 'watchDynamicBanner(\'affDyn2\'' in src and 'if (idx === 1)' in src)
chk('[광고] STEP 2 이동·AI 완료 때 띠가 헤더 아래로 보이게(revealAdAboveFlow)',
    'function revealAdAboveFlow()' in src and src.count('revealAdAboveFlow()') >= 3 and "querySelector('header')" in src)

# ══ ④ 📖 사용법 = 상단 모달 ══
chk('[사용법] 헤더 ⚙️ API 키 옆 📖 사용법 버튼', 'id="keyBadge"' in html and 'id="guideBtn"' in html and
    html.index('id="keyBadge"') < html.index('id="guideBtn"'))
chk('[사용법] 모달 #guideModal + 본문 #guideBody', 'id="guideModal"' in html and 'id="guideBody"' in html)
chk('[사용법] 본문 하단 사용설명서는 화면에서 숨김(#guideSrc)', 'id="guideSrc"' in html and '#guideSrc { display:none !important; }' in css)
chk('[사용법] 열기/닫기 함수', 'function openGuideModal()' in src and 'function closeGuideModal()' in src and
    'getElementById(\'guideSrc\').innerHTML' in src.replace("'guideSrc'", "'guideSrc'") or
    "getElementById('guideSrc')" in src)
chk('[사용법] 모달 본문 스크롤(.modal.wide · .guide-body)', '.modal.wide' in css and '.guide-body { overflow:auto' in css)
guide_src = re.search(r'<div id="guideSrc".*?</section>', html, re.S)
g = guide_src.group(0) if guide_src else ''
chk('[사용법] 장문 설명서는 모달 원문에 그대로(Flow 순서 2곳 이상)', g.count('Video Frames') >= 2)
chk('[사용법] 직접 멘트 항목 추가(v3.9.24)', '직접 멘트 한 번에 넣기(v3.9.24)' in g)

# ══ ⑤ UI 심플화 ══
steps = re.search(r'<div class="steps">(.*?)</div>', html, re.S).group(1)
chk('[심플] 3단계 안내의 Flow 장문은 접힌 details(요약 1줄)', '<details class="flowhow">' in steps and '<summary>' in steps)
chk('[심플] 결과 카드는 접힌 details', '<details class="adv" id="advBox">' in html)
chk('[심플] 사진 안내 1줄로 축약', '순서대로 1장 = 1컷 · 누르면 그 컷으로 이동' in html)
chk('[심플] CSS — .manual · .chip3d · .mresult', re.search(r'\.manual \{', css) is not None and
    re.search(r'\.chip3d \{', css) is not None and re.search(r'\.mresult \{', css) is not None)
chk('[심플] 컷 카드에 자막 1줄 표시(.ccap)', '.cut .ccap {' in css and 'class="ccap' in src)

# ══ ⑥ 파서 단위 검증 (quickjs) ══
m = re.search(r"(const MANUAL_CIRCLED.*?\nfunction setManualResult)", src, re.S)
chk('[JS] parseManualText 추출', bool(m))
if m:
    ctx = quickjs.Context()
    ctx.eval(m.group(1).rsplit('function setManualResult', 1)[0] + r'''
    globalThis.j = function(x){ return JSON.stringify(x); };
    globalThis.__a = j(parseManualText("골프카트 탈 때\n꼭 있는 유형 4가지 🚩\n1. 출발만 하려 하면 짐 챙기는 타입 🎒\n2. 타자마자 인간 내비게이션 되는 타입 👉\n3. 방금 샷 망하고 계속 조용해지는 타입 😶\n4. 뒷자리에서 잠드는 타입 💤"));
    globalThis.__b = j(parseManualText("회식 자리 유형 1. 먼저 메뉴 고르는 사람 2. 계속 건배하는 사람 3. 조용히 먹는 사람4. 계산하는 사람"));
    globalThis.__c = j(parseManualText("① 첫째 ② 둘째 ③ 셋째"));
    globalThis.__d = j(parseManualText("제목\n1) a\n2) b\n3) c"));
    globalThis.__e = j(parseManualText("3초면 1.5배 빠른 2:30 방법"));
    globalThis.__f = j(parseManualText("  제목만 있음  "));
    ''')
    a = json.loads(ctx.eval('globalThis.__a'))
    b = json.loads(ctx.eval('globalThis.__b'))
    c = json.loads(ctx.eval('globalThis.__c'))
    d = json.loads(ctx.eval('globalThis.__d'))
    e = json.loads(ctx.eval('globalThis.__e'))
    f = json.loads(ctx.eval('globalThis.__f'))
    chk('[파서] 줄바꿈 목록 — 제목 2줄 + 항목 4개', a['titleLines'] == ['골프카트 탈 때', '꼭 있는 유형 4가지 🚩'] and len(a['items']) == 4, a)
    chk('[파서] 제목 줄이 hook1·hook2 로', a['titleLines'][0] == '골프카트 탈 때' and a['titleLines'][1] == '꼭 있는 유형 4가지 🚩')
    chk('[파서] 1. 항목 경계 정확', a['items'][0] == '출발만 하려 하면 짐 챙기는 타입 🎒' and a['items'][3] == '뒷자리에서 잠드는 타입 💤', a['items'])
    chk('[파서] 한 줄에 붙여 쓴 "3. 그렇고4. 전렇고" 도 분리', b['items'] == ['먼저 메뉴 고르는 사람', '계속 건배하는 사람', '조용히 먹는 사람', '계산하는 사람'], b)
    chk('[파서] 제목 = 번호 앞 텍스트', b['titleLines'] == ['회식 자리 유형'], b['titleLines'])
    chk('[파서] 원형 숫자 ①②③ 지원', c['items'] == ['첫째', '둘째', '셋째'], c)
    chk('[파서] 1) 형태 지원', d['titleLines'] == ['제목'] and len(d['items']) == 3, d)
    chk('[파서] 소수·시각(1.5배·2:30)은 목록으로 오인하지 않음', e['items'] == [] and len(e['titleLines']) == 1, e)
    chk('[파서] 번호 없으면 제목만', f['titleLines'] == ['제목만 있음'] and f['items'] == [], f)

# ══ ⑦ 실제 적용 시나리오 (전체 스크립트 실행 · DOM 스텁) ══
stub = re.search(r"stub = r'''(.*?)'''", open('_dev/test_shorts_3d.py', encoding='utf-8').read(), re.S).group(1)
prelude = r'''
globalThis.__toast = [];
const __origToast = toast;
globalThis.toast = function(msg){ __toast.push(String(msg)); };
function pad(num, n){ let s = String(num); while (s.length < n) s = '0' + s; return s; }
function eq(a, b, msg){ if (a !== b) throw new Error((msg || '') + ' expected ' + b + ' got ' + a); }
function hasArr(a, v, msg){ if (a.indexOf(v) < 0) throw new Error((msg || '') + ' 누락: ' + v); }
function has(s, k, msg){ if (String(s).indexOf(k) < 0) throw new Error((msg || '') + ' 누락: ' + k); }
function caps(){ return JSON.parse(document.getElementById('captionsJson').value); }
function mkPhotos(n){
  photos = []; aiAnalyzed = false;
  for (let i = 0; i < n; i++) photos.push({ img:{ naturalWidth:900, naturalHeight:1200 }, dir: i%2?-1:1, dir2: i%3===2?1:-1,
    url:'blob:v'+i, promptEn:'base prompt ' + (i + 1), video:null });
  renderPhotos();
}
function fillManual(txt){ document.getElementById('manualTa').value = txt; return applyManualText(); }
'''
tests = r'''
function T(name, fn){ try { fn(); print('PASS ' + name); } catch(e){ print('FAIL ' + name + ' :: ' + (e && e.message || e)); } }

T('사진 4장 + 제목2줄 + 1~4 → hook1·hook2·컷 자막 4개', function(){
  setMode('photo', null);
  mkPhotos(4);
  document.getElementById('hook1').value = 'OLD'; document.getElementById('hook2').value = '';
  const ok = fillManual('골프카트 탈 때\n꼭 있는 유형 4가지 🚩\n1. 출발만 하려 하면 짐 챙기는 타입 🎒\n2. 타자마자 인간 내비게이션 되는 타입 👉\n3. 방금 샷 망하고 계속 조용해지는 타입 😶\n4. 뒷자리에서 잠드는 타입 💤');
  eq(ok, true, '적용 결과');
  eq(document.getElementById('hook1').value, '골프카트 탈 때', '훅1');
  eq(document.getElementById('hook2').value, '꼭 있는 유형 4가지 🚩', '훅2');
  const c = caps();
  eq(c.length, 4, '자막 4컷');
  eq(c[0].lines[0], '출발만 하려 하면 짐 챙기는 타입 🎒', '1컷');
  eq(c[3].lines[0], '뒷자리에서 잠드는 타입 💤', '4컷');
  eq(c[0].start, 0, '1컷 시작'); eq(c[3].end, 20, '4컷 끝(4×5초)');
  eq(document.getElementById('clipEnd').value, '20.0', '총 길이');
  has(document.getElementById('manualResult').innerHTML, '컷 4개', '적용 안내');
  has(document.getElementById('aiStatus').textContent, '직접 멘트 적용', '상태줄');
});

T('3D 모드 — 첫 줄이 표지 제목(captions[0]) · 1~4가 유형 ①~④', function(){
  document.getElementById('channel').value = '3D유형';
  document.getElementById('capStyle').value = '3d';
  setMode('photo', null);
  mkPhotos(4);
  const ok = fillManual('골프카트 탈 때\n꼭 있는 유형 4가지 🚩\n1. A형\n2. B형\n3. C형\n4. D형');
  eq(ok, true, '적용');
  const c = caps();
  eq(c.length, 5, '제목 1 + 유형 4 = 5슬롯');
  eq(c[0].lines[0], '골프카트 탈 때', '표지 1줄');
  eq(c[0].lines[1], '꼭 있는 유형 4가지 🚩', '표지 2줄');
  eq(c[1].lines[0], 'A형', '①');
  eq(c[4].lines[0], 'D형', '④');
  eq(c[4].end, 25, '25초');
  document.getElementById('capStyle').value = 'auto';
  document.getElementById('channel').value = '공통';
});

T('줄이 더 많으면 지금 컷 수만큼만 + 안내', function(){
  setMode('photo', null);
  mkPhotos(4);
  fillManual('제목\n1. a\n2. b\n3. c\n4. d\n5. e\n6. f');
  const c = caps();
  eq(c.length, 4, '컷 4개 유지');
  has(document.getElementById('manualResult').innerHTML, '앞 4개만', '초과 안내');
});

T('번호 없음(제목만) → 훅만 들어가고 안내', function(){
  setMode('photo', null);
  mkPhotos(4);
  document.getElementById('captionsJson').value = '[]';
  fillManual('제목만 있음');
  eq(document.getElementById('hook1').value, '제목만 있음', '훅1');
  has(document.getElementById('manualResult').innerHTML, '제목만', '안내');
});

T('빈 입력은 적용하지 않고 경고', function(){
  document.getElementById('manualTa').value = '   ';
  eq(applyManualText(), false, '빈 입력');
  has(document.getElementById('manualResult').innerHTML, '먼저', '경고');
});

T('영상 모드 — 항목을 클립 구간에 시간순 배분', function(){
  setMode('video', null);
  document.getElementById('clipStart').value = '0';
  document.getElementById('clipEnd').value = '10';
  fillManual('제목\n1. aa\n2. bb');
  const c = caps();
  eq(c.length, 2, '2개');
  eq(c[0].start, 0, '1번 시작'); eq(c[1].start, 5, '2번 시작(10÷2)');
  eq(document.getElementById('hook1').value, '제목', '훅1');
});

T('goStep2 — 영상 모드에서는 STEP 2 없음 안내', function(){
  setMode('video', null);
  eq(goStep2(), false, '영상 모드');
  has(document.getElementById('aiStatus').textContent, '사진 모드', '안내');
});

T('사진 없이 사진 모드에서 적용 → 제목만 넣고 안내', function(){
  setMode('photo', null);
  photos = []; renderPhotos();
  fillManual('제목\n1. a\n2. b');
  eq(document.getElementById('hook1').value, '제목', '훅1');
  has(document.getElementById('manualResult').innerHTML, '사진을 고른 뒤', '안내');
});

T('컷 카드에 적용된 자막이 1줄로 보인다', function(){
  setMode('photo', null);
  mkPhotos(3);
  fillManual('제목\n1. 첫 컷 자막\n2. 둘째 컷 자막\n3. 셋째 컷 자막');
  const h = document.getElementById('photoCuts').innerHTML;
  has(h, '자막 · 첫 컷 자막', '1컷 자막 표시');
  has(h, '자막 · 셋째 컷 자막', '3컷 자막 표시');
});
'''
ctx = quickjs.Context()
ctx.eval(stub + prelude + src + tests)
log = ctx.eval('JSON.stringify(__log)')
for line in json.loads(log):
    print(line)
    if line.startswith('PASS'):
        pass_n += 1
    elif line.startswith('FAIL'):
        fail_n += 1

# ══ ⑧ 버전 동기화 ══
chk('[문서] index.html v3.9.24', 'Park Lab AI Office v3.9.24' in index_html)
chk('[문서] index.html 업데이트 내역 v3.9.24', 'ai-office v3.9.24 쇼츠' in index_html)
chk('[문서] index.html 결재라인 v3.9.24', 'v3.9.24 · AI 자동 쇼츠' in index_html)
chk('[문서] README.md v3.9.24 섹션', '## v3.9.24' in readme)
chk('[문서] README.md 현행 버전 표기(v3.9.24 · 피클 5계정)', 'v3.9.24 · 피클 5계정' in readme)

print(f'-- {pass_n} PASS / {fail_n} FAIL')
sys.exit(0 if fail_n == 0 else 1)
