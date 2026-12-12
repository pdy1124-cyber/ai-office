#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v7.2.0 — ai-office/index.html 에 잠금 영역 안 Park Lab 현황 + VIP 권한 모드 삽입.

한 번만 실행하는 패치(적용 완료 · git 7df 이후 재실행 불필요). 조각 원본은 _dev/_v720/ 에 있다.
"""
import io
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IDX = os.path.join(ROOT, "index.html")
DEV = os.path.join(ROOT, "_dev", "_v720")


def read(p):
    with io.open(p, encoding="utf-8") as f:
        return f.read()


def once(s, old, new, tag):
    n = s.count(old)
    if n != 1:
        sys.exit("FAIL[%s] anchor count=%d" % (tag, n))
    return s.replace(old, new, 1)


html = read(IDX)
css = read(os.path.join(DEV, "_v720_lock_css.html"))
body = read(os.path.join(DEV, "_v720_lock_body.html")).rstrip("\n") + "\n"
js = read(os.path.join(DEV, "_v720_vip.js")).rstrip("\n") + "\n"

# 1) CSS — 잠금 영역 CSS 뒤, 성장 지표 섹션 앞
anchor = "/* ══════ 성장 지표 · 검수 기준 (2026-12-09) · gx- 접두사로 기존 클래스와 분리 ══════"
html = once(html, anchor, css.rstrip("\n") + "\n" + anchor, "css")

# 2) 잠금 본문 — 동적 피드 자리 + 두 섹션
html = once(html,
            '    <div class="lock-body" id="lockBody" hidden></div>',
            '    <div class="lock-body" id="lockBody" hidden>\n' + body + '    </div>',
            "body")

# 3) renderCorp — 잠금 본문 전체가 아니라 #corpFeed 만 갈아끼운다(정적 섹션 보존)
html = once(html,
            'function renderCorp(d){\n  var body = document.getElementById("lockBody");\n  if (!body || !d) return;',
            'function renderCorp(d){\n  var body = document.getElementById("lockBody");\n  var feed = document.getElementById("corpFeed");\n  if (!body || !feed || !d) return;',
            "renderCorp-a")
html = once(html,
            '  body.innerHTML = h;\n  body.hidden = false;\n}',
            '  feed.innerHTML = h;\n  body.hidden = false;\n}',
            "renderCorp-b")

# 4) 잠금 해제 성공 → Park Lab·VIP 섹션 진입(청소 + vip-keys.json 로드)
html = once(html,
            '    lockMsg("ok", "복호화 완료 — " + (d.updated || "") + " 기준 " + ((d.feed || []).length) + "건");\n    corpTouch();',
            '    lockMsg("ok", "복호화 완료 — " + (d.updated || "") + " 기준 " + ((d.feed || []).length) + "건");\n    corpTouch();\n    try { vipEnter(); } catch(e){}',
            "unlock")

# 5) 다시 잠그기 → 평문 키·해시 즉시 소거, 정적 섹션은 hidden 으로만 숨긴다
html = once(html,
            'function corpLock(msg){\n  CORP.unlocked = false;\n  clearTimeout(CORP.timer);',
            'function corpLock(msg){\n  CORP.unlocked = false;\n  clearTimeout(CORP.timer);\n  try { vipClearPlain(); } catch(e){}',
            "lock")
html = once(html,
            '  var body = document.getElementById("lockBody");\n  if (body){ body.innerHTML = ""; body.hidden = true; }\n  corpShowUnlocked(false);',
            '  var body = document.getElementById("lockBody");\n  var feed = document.getElementById("corpFeed");\n'
            '  /* 잠글 때는 복호화된 피드만 지운다 — 정적 섹션(Park Lab 현황·권한 모드)은\n'
            '     hidden 으로 함께 숨고, 다음 해제 때 그대로 다시 쓴다. */\n'
            '  if (feed) feed.innerHTML = "";\n  if (body) body.hidden = true;\n  corpShowUnlocked(false);',
            "lock-wipe")

# 6) VIP 모듈 — initCorp 앞
anchor2 = "(function initCorp(){"
html = once(html, anchor2, js + "\n" + anchor2, "js")

# 7) 표기 — v7.2.0
html = html.replace("Park Lab AI Office v7.1.1 · 유튜브 6채널 성장 지표",
                    "Park Lab AI Office v7.2.0 · 유튜브 6채널 성장 지표", 1)
html = html.replace("Park Lab AI Office v7.1.1 (2026-12-12)", "Park Lab AI Office v7.2.0 (2026-12-12)", 1)
html = html.replace('AI OFFICE v7.1.1', 'AI OFFICE v7.2.0', 1)

# 8) 변경 이력 맨 위에 이번 판 추가
chg_anchor = '    <p><b>12-11 04:25 — 표기·기술 결함 정리(모바일 넘침·중복 id·깨진 링크)</b>'
chg_new = ('    <p><b>12-12 09:30 v7.2.0 — 잠금 영역에 Park Lab 앱 현황 · 권한 모드(VIP 무료 보안키)</b> — '
           '대표 지시 「우리 현황판에 권한 모드 넣어서 붙여」로 <b>비밀번호 잠금 팀 영역 안에만</b> 두 섹션을 넣었습니다. '
           '① <b>Park Lab 앱 현황</b> — <b>Park Lab 3-in-1 아케이드</b>(패키지 <code>com.parklab.minigame3</code> · 미니게임 3종 · 무료+AdMob · 광고 제거 인앱결제 · '
           '개인정보처리방침 2026-12-12 시행)와 <b>씬샷(SceneShot) AI 카메라</b> 카드를 두고, 출시·빌드·정기 갱신은 저장소에서 확인된 값만 적었습니다. '
           '씬샷은 공개 저장소 6곳·현황판 어디에도 자료가 없어 <b>미확인</b>으로 표기했습니다(수치 지어내지 않음). '
           '② <b>권한 모드</b> — <code>crypto.getRandomValues</code>로 편향 없이 <code>PLV-XXXX-…</code> 20자(≈98비트) 키를 만들고, '
           '<code>crypto.subtle.digest(\'SHA-256\')</code>로 해시를 계산해 <b>평문 키(전달용)와 해시 각각 원클릭 복사</b>를 붙였습니다. '
           '③ <b>vip-keys.json</b> — 앱별 SHA-256 해시 목록(<code>grants[]</code>)과 이벤트 할인가(<code>event.prices</code>)만 담는 초기 파일을 저장소 루트에 추가했고, '
           '잠금 영역에서 이 파일을 불러와 <b>라벨·적용 앱·상태·해시 일부</b>를 보고 새 해시 추가·폐기/복구·할인가 수정 후 '
           '<b>복사·다운로드·GitHub 편집 바로가기</b>로 내보냅니다. '
           '④ <b>보안</b> — 평문 키는 화면 메모리에만 있고 다시 잠그기·15분 유휴·새로고침에 지워지며, 내보내기 함수는 해시만 골라 담습니다. '
           '해시 형식(hex 64자)이 아닌 값은 불러올 때 버려서 평문·오타가 파일로 새지 않게 막았습니다. '
           '공개 영역에는 두 섹션의 문구·UI가 전혀 나오지 않습니다(잠금 전 <code>#lockBody</code> hidden).</p>\n')
html = once(html, chg_anchor, chg_new + chg_anchor, "changelog")

with io.open(IDX, "w", encoding="utf-8") as f:
    f.write(html)
print("patched index.html — %d bytes" % len(html))
