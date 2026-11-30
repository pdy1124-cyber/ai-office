"""v3.9.22 실브라우저 검증 (Playwright/Chromium)

① shorts.html / index.html 콘솔·페이지 에러 0
② ✨ AI 버튼 바로 위 💬 주제·제목 명령어 칸 — 영상 모드·사진 모드 둘 다에서 보인다
③ 퀵 칩 4개: 누르면 채움 · 같은 칩 다시 누르면 비움 · 활성 표시 + 안내가 바뀐다
④ 프롬프트 실측 — 입력값이 있으면 buildPrompt·buildPrompt3D·buildPromptMulti·buildRetimePrompt 첫 글자가
   [대표/사용자 직접 지정 주제·명령어 — 최우선 반영]: "…" / 비면 사진 전체 공통 주제 규칙(절대 금지·체크리스트)
⑤ 모드 전환(영상 ↔ 사진)해도 입력값이 남는다(공용 칸)
⑥ 390px 폰 폭 — 칸·칩 4개가 잘리지 않고 가로 스크롤이 없다
⑦ index.html 상단 텍스트 깨짐 없음(body 직계 텍스트 노드 0 · head meta/title 안전) · 버전 v3.9.22
⑧ 스크린샷 저장 (_dev/_verify_v3922)

사용: python3 _dev/browser_verify_v3922.py [url|file] [index]
"""
import json
import os
import sys
from playwright.sync_api import sync_playwright

TARGET = sys.argv[1] if len(sys.argv) > 1 else os.path.abspath('shorts.html')
URL = TARGET if TARGET.startswith('http') else 'file://' + TARGET
LIVE = TARGET.startswith('http')
OUT = '_dev/_verify_v3922/live' if LIVE else '_dev/_verify_v3922'
os.makedirs(OUT, exist_ok=True)
_ix = sys.argv[2] if len(sys.argv) > 2 else 'index.html'
INDEX = _ix if _ix.startswith('http') else os.path.abspath(_ix)
INDEX_URL = INDEX if INDEX.startswith('http') else 'file://' + INDEX

report = []

BIN = '/workspace/.preview_bin/chrome-headless-shell-linux64/chrome-headless-shell'
LIBS = '/workspace/_browserlibs/root/usr/lib/x86_64-linux-gnu:/workspace/.preview_bin/libs/usr/lib/x86_64-linux-gnu'
LAUNCH = {}
if os.path.exists(BIN):
    os.environ['LD_LIBRARY_PATH'] = LIBS + ((':' + os.environ['LD_LIBRARY_PATH']) if os.environ.get('LD_LIBRARY_PATH') else '')
    LAUNCH['executable_path'] = BIN


def log(name, ok, detail=''):
    report.append((name, ok, detail))
    print(('PASS ' if ok else 'FAIL ') + name + ((' :: ' + str(detail)) if detail else ''))


HINT = '요즘 릴스 핫한 여친룩 7가지'

with sync_playwright() as pw:
    browser = pw.chromium.launch(**LAUNCH, args=['--autoplay-policy=no-user-gesture-required', '--mute-audio'])

    page = browser.new_page(viewport={'width': 390, 'height': 844})
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.on('console', lambda m: errors.append('console:' + m.text) if m.type == 'error' else None)
    page.goto(URL)
    page.wait_for_timeout(700)

    # ── ② 영상 모드(기본)에서 보이는가 ──
    vis = page.evaluate("""() => {
      const box = document.querySelector('.aihint');
      const inp = document.getElementById('aiTopicHint');
      const chips = [...document.querySelectorAll('.topicchip')];
      const r = inp.getBoundingClientRect();
      const br = document.getElementById('aiBtn').getBoundingClientRect();
      return { has: !!box, inpVisible: !!(inp.offsetParent), chips: chips.length,
               chipsVisible: chips.every(c => c.offsetParent),
               gap: Math.round(br.top - r.bottom), // 입력칸 아래 → AI 버튼까지 거리
               between: r.bottom <= br.top,
               placeholder: inp.placeholder };
    }""")
    log('영상 모드 — 주제 칸·칩 4개 보임 · ✨ AI 버튼 바로 위', vis['has'] and vis['inpVisible'] and vis['chips'] == 4
        and vis['chipsVisible'] and vis['between'], json.dumps(vis, ensure_ascii=False))
    log('placeholder 안내 문구', '예: 요즘 릴스 핫한 여친룩 7가지' in vis['placeholder']
        and '비우면 사진 보고 자동' in vis['placeholder'], vis['placeholder'])

    # ── ③ 칩 — 채우기 / 다시 누르면 비우기 / 안내 전환 ──
    page.click('.topicchip:nth-child(2)')
    st1 = page.evaluate("""() => ({ v: document.getElementById('aiTopicHint').value,
      on: [...document.querySelectorAll('.topicchip')].map(c => c.classList.contains('on')),
      note: document.getElementById('topicHintNote').innerHTML })""")
    log('칩 누르면 입력칸에 채워지고 그 칩만 활성', st1['v'] == '반전 매력 비교' and st1['on'] == [False, True, False, False],
        json.dumps({'v': st1['v'], 'on': st1['on']}, ensure_ascii=False))
    log('안내가 "최우선으로 들어갑니다"로 바뀜', '최우선' in st1['note'] and '①~N' in st1['note'], st1['note'][:80])

    page.click('.topicchip:nth-child(2)')
    st2 = page.evaluate("""() => ({ v: document.getElementById('aiTopicHint').value,
      on: [...document.querySelectorAll('.topicchip')].map(c => c.classList.contains('on')),
      note: document.getElementById('topicHintNote').innerHTML })""")
    log('같은 칩 다시 누르면 비워져 자동으로 돌아감', st2['v'] == '' and not any(st2['on']) and '한 장(헬스장 등)' in st2['note'],
        json.dumps({'v': st2['v'], 'on': st2['on'], 'note': st2['note'][:60]}, ensure_ascii=False))

    # ── ④ 프롬프트 실측 ──
    def prompts():
        return page.evaluate("""() => ({
          photo: buildPrompt(20, 4),
          v3d: buildPrompt3D(25, 4),
          multi: buildPromptMulti([{name:'a.mp4',dur:6},{name:'b.mp4',dur:7}], 11),
          retime: (function(){
            ['channel','hook1','hook2','badge','speaker','source','twist','twistLine','twistAt','closing','pinnedComment']
              .forEach(id => { const e = document.getElementById(id); if (e) e.value = ''; });
            document.getElementById('channel').value = '공통';
            return buildRetimePrompt(0, 20, 8);
          })()
        })""")

    empty = prompts()
    log('빈칸 — 사진·3D 프롬프트에 "1~2장만 보고 제목 금지" 기본 규칙', all(
        '[절대 금지 — 한두 장만 보고 제목 정하기]' in empty[k] for k in ('photo', 'v3d')),
        ', '.join(k for k in ('photo', 'v3d') if '[절대 금지 — 한두 장만 보고 제목 정하기]' not in empty[k]) or 'ok')
    log('빈칸 — 사진 전체 훑기·넓은 제목·체크리스트', all(
        s in empty['photo'] for s in ('사진 4장을 전부 먼저 훑는다', '"상황별 반전 매력 4가지"', '[출력 전 체크리스트 — 스스로 검수]')))
    log('빈칸 — 프롬프트에 [대표 지정] 블록이 없다', all('[대표/사용자 직접 지정' not in empty[k] for k in empty))

    page.fill('#aiTopicHint', HINT)
    page.wait_for_timeout(120)
    filled = prompts()
    head = '[대표/사용자 직접 지정 주제·명령어 — 최우선 반영]: "' + HINT + '"'
    log('입력 — 4곳 모두 첫 글자부터 최우선 명령어', all(filled[k].startswith(head) for k in ('photo', 'v3d', 'multi', 'retime')),
        ', '.join(k for k in filled if not filled[k].startswith(head)) or 'ok')
    log('입력 — 1:1·컷 수·자막 수 규칙은 그대로', '[1:1 엄수 — 1칸 밀림 금지]' in filled['photo']
        and 'captions는 정확히 5개(4장 + 제목 1)' in filled['v3d'])
    log('입력 — 빈칸용 기본 규칙은 빠진다(명령어 우선)', '[절대 금지 — 한두 장만 보고 제목 정하기]' not in filled['photo']
        and '[절대 금지 — 한두 장만 보고 제목 정하기]' not in filled['v3d'])

    # ── ⑤ 모드 전환해도 남는가(공용 칸) ──
    page.evaluate("() => setMode('photo', document.querySelectorAll('#modeSeg button')[1])")
    page.wait_for_timeout(250)
    photo_state = page.evaluate("""() => ({ v: document.getElementById('aiTopicHint').value,
      vis: !!document.getElementById('aiTopicHint').offsetParent })""")
    log('사진 모드에서도 칸이 보이고 입력값 유지', photo_state['vis'] and photo_state['v'] == HINT,
        json.dumps(photo_state, ensure_ascii=False))
    page.locator('.aihint').screenshot(path=f'{OUT}/topic_field_photo390.png')

    page.evaluate("() => setMode('video', document.querySelectorAll('#modeSeg button')[0])")
    page.wait_for_timeout(250)
    back = page.evaluate("""() => ({ v: document.getElementById('aiTopicHint').value,
      vis: !!document.getElementById('aiTopicHint').offsetParent })""")
    log('영상 모드로 돌아와도 입력값 유지', back['vis'] and back['v'] == HINT, json.dumps(back, ensure_ascii=False))

    # ── ⑥ 390px 가로 넘침 없음 ──
    ov = page.evaluate("""() => {
      const doc = document.documentElement;
      const chips = [...document.querySelectorAll('.topicchip')].map(c => {
        const r = c.getBoundingClientRect();
        return { t: c.textContent.trim(), l: Math.round(r.left), r: Math.round(r.right) };
      });
      return { scrollW: doc.scrollWidth, innerW: window.innerWidth,
               chipOver: chips.filter(c => c.l > window.innerWidth || c.r > window.innerWidth + 1),
               chips };
    }""")
    log('390px — 가로 스크롤 없음 · 칩 4개 모두 화면 안', ov['scrollW'] <= ov['innerW'] + 1 and not ov['chipOver'],
        json.dumps({'scrollW': ov['scrollW'], 'innerW': ov['innerW'], 'chipOver': ov['chipOver']}, ensure_ascii=False))

    # 320px 좁은 폰
    page.set_viewport_size({'width': 320, 'height': 780})
    page.wait_for_timeout(250)
    ov2 = page.evaluate("""() => {
      const doc = document.documentElement;
      const chips = [...document.querySelectorAll('.topicchip')];
      return { scrollW: doc.scrollWidth, innerW: window.innerWidth,
               over: chips.filter(c => c.getBoundingClientRect().right > window.innerWidth + 1).length,
               rows: new Set(chips.map(c => Math.round(c.getBoundingClientRect().top))).size };
    }""")
    log('320px — 칩이 접혀도(2줄) 잘리지 않고 가로 스크롤 없음',
        ov2['scrollW'] <= ov2['innerW'] + 1 and ov2['over'] == 0,
        json.dumps(ov2, ensure_ascii=False))
    page.locator('.aihint').screenshot(path=f'{OUT}/topic_field_320.png')
    page.set_viewport_size({'width': 390, 'height': 844})
    page.wait_for_timeout(200)

    # 3D 프리셋 상태의 화면도 한 장
    page.click('#preset3dBtn')
    page.wait_for_timeout(300)
    page.evaluate("() => document.querySelector('.aihint').scrollIntoView({block:'center'})")
    page.wait_for_timeout(200)
    page.screenshot(path=f'{OUT}/shorts_390_field.png')

    log('shorts.html 콘솔·페이지 에러 0', not errors, ' / '.join(errors[:4]))

    # ── ⑦ index.html ──
    page2 = browser.new_page(viewport={'width': 430, 'height': 900})
    errs2 = []
    page2.on('pageerror', lambda e: errs2.append(str(e)))
    page2.on('console', lambda m: errs2.append('console:' + m.text) if m.type == 'error' else None)
    page2.goto(INDEX_URL)
    page2.wait_for_timeout(900)
    top = page2.evaluate("""() => {
      const direct = [];
      for (const n of document.body.childNodes) {
        if (n.nodeType === 3 && String(n.textContent).trim()) direct.push(String(n.textContent).trim().slice(0, 40));
      }
      const metas = [...document.querySelectorAll('meta[name=description], meta[property="og:title"], meta[property="og:description"]')]
        .map(m => m.getAttribute('content'));
      return { direct, title: document.title, metas, hasLog: (document.body.innerText || '').indexOf('v3.9.22') >= 0 };
    }""")
    log('index.html body 직계 텍스트 노드 0건', len(top['direct']) == 0, str(top['direct']))
    log('index.html title/meta v3.9.22', 'v3.9.22' in top['title'] and all('v3.9.22' in (m or '') for m in top['metas'][:2])
        and len(top['metas'][2] or '') > 20, top['title'] + ' || ' + ' | '.join((m or '')[:50] for m in top['metas']))
    log('index.html 본문에 v3.9.22 업데이트 내역 노출', top['hasLog'])
    log('index.html 콘솔·페이지 에러 0', not errs2, ' / '.join(errs2[:4]))
    page2.screenshot(path=f'{OUT}/index_top.png', clip={'x': 0, 'y': 0, 'width': 430, 'height': 700})
    browser.close()

bad = [r for r in report if not r[1]]
print(f'-- {len(report) - len(bad)} PASS / {len(bad)} FAIL')
sys.exit(0 if not bad else 1)
