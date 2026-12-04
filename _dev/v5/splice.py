import re, sys

p = 'index.html'
s = open(p, encoding='utf-8').read()
orig_len = len(s)
css = open('_dev/v5/v5.css', encoding='utf-8').read()
hero = open('_dev/v5/hero.html', encoding='utf-8').read()
engine = open('_dev/v5/engine.js', encoding='utf-8').read()

def cut(s, start_marker, end_marker, new, keep_end=True, label=""):
    i = s.index(start_marker)
    j = s.index(end_marker, i)
    if not keep_end:
        j += len(end_marker)
    print(f"[{label}] {i}..{j} ({s.count(chr(10), 0, i)+1}행 ~ {s.count(chr(10),0,j)+1}행)")
    return s[:i] + new + s[j:]

# 1) CSS 삽입
assert s.count('</style>\n</head>') == 1
s = s.replace('</style>\n</head>', css + '\n</style>\n</head>')

# 2) 히어로 HTML 교체
s = cut(s, '  <!-- ══ v4.0.0 풀스크린 골프장 무대 ══ -->', '  </header>\n', hero, keep_end=False, label='hero')

# 3) walkerEls 선언 정리
s = s.replace('var stationEls = {}, walkerEls = {}, pos = {};', 'var stationEls = {};')

# 4) 옛 워커 빌더/상태/이동 제거 (clampBubble 앞까지)
s = cut(s, 'var PLATE_META = {', '/* 말풍선이 장면 밖으로 나가지 않게 안쪽으로 밀어 넣는다 */', '', label='walker-old')

# 5) 결재 엔진 → 라운드 엔진
s = cut(s, '/* =========================================================\n   6. 결재라인 엔진\n   ========================================================= */',
        '/* =========================================================\n   7. 대시보드 렌더', engine + '\n', label='engine')

# 6) buildWalkers() 호출 교체
s = s.replace('buildStations();\nbuildWalkers();\nbuildChips();', 'buildStations();\nbuildActors();\nbuildChips();')

# 7) STILL 블록 → 라운드 시작
old_start = '/* 캡처·공유용 정지 모드: ?still=1 (브리핑 장면 고정) */'
i = s.index(old_start)
j = s.index('/* =========================================================\n   v4.0.0 — 풀스크린 골프장 무대', i)
new_start = '''/* 라운드 시작 — ?still=1 이면 4번 홀 퍼팅 장면에서 멈춘다 */
var STILL = false;
try { STILL = new URLSearchParams(location.search).get("still") === "1"; } catch(e){}
if (STILL){
  document.body.classList.add("still");
  setRoundOn(false);
  goPhase(3);
} else {
  setTimeout(function(){ startRound(); }, 800);
}
'''
s = s[:i] + new_start + s[j:]

# 8) 옛 라이브 캠 IIFE 제거
s = cut(s, '/* ── 필드 라이브 캠 — 실사 여성 골퍼 4종 ── */', '/* ── 히어로 날짜 · 대표 승인 대기 수 ── */', '', label='video')

open(p, 'w', encoding='utf-8').write(s)
print('done', orig_len, '->', len(s))
