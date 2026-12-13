#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""기능 회귀 검증 — 디자인 레이어 적용 후에도 기존 동작이 그대로인지.

- 렌더 개수는 디자인 적용 전 파일(_dev/design/index.before.html)의 실측치와 비교한다.
- 상호작용: 승인 모달 · 미리보기 모달 · 멤버 패널 · 결재라인 시뮬레이터 · 라이트 테마.
실행: python3 _dev/design/verify_func.py
"""
import json
import os
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BASE_M = os.path.join(ROOT, "downloads/design-new2/m_before.json")

# 디자인 적용 전 실측치 (index.before.html · 2026-12-14)
EXPECT = {
    "pc": {"tools": 9, "yt": 6, "blog": 3, "sns": 4, "chips": 21, "stations": 8, "booth": 4,
           "kpi": 4, "pcard": 29, "fstep": 7, "gxrows": 13, "guide": 6, "stack": 8, "pipe": 7,
           "apprRows": 5},
    "mo": {"tools": 9, "yt": 6, "blog": 3, "sns": 4, "chips": 21, "stations": 8, "booth": 4,
           "kpi": 4, "pcard": 29, "fstep": 7, "gxrows": 13, "guide": 6, "stack": 8, "pipe": 7,
           "apprRows": 5},
}
if os.path.exists(BASE_M):
    j = json.load(open(BASE_M, encoding="utf-8"))
    for tag in ("pc", "mo"):
        for k in EXPECT[tag]:
            EXPECT[tag][k] = j[tag][k]

R = []


def chk(tag, cond, label):
    R.append((tag, bool(cond), label))
    print(("PASS" if cond else "FAIL"), "[%s] %s" % (tag, label))


class Q(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


srv = ThreadingHTTPServer(("127.0.0.1", 0), partial(Q, directory=ROOT))
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = "http://127.0.0.1:%d/" % srv.server_address[1]

status = json.load(open(os.path.join(ROOT, "data/live-status.json"), encoding="utf-8"))

with sync_playwright() as pw:
    b = pw.chromium.launch()
    for tag, vp in (("pc", {"width": 1440, "height": 900}), ("mo", {"width": 390, "height": 844})):
        ctx = b.new_context(viewport=vp)
        p = ctx.new_page()
        errs, bad = [], []
        p.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        p.on("pageerror", lambda e: errs.append("pageerror:" + str(e)))
        p.on("response", lambda r: bad.append("%s %s" % (r.status, r.url)) if r.status >= 400 else None)
        p.goto(base + "index.html", wait_until="networkidle", timeout=90000)
        p.wait_for_timeout(2500)

        c = p.evaluate("""() => ({
          tools: document.querySelectorAll('#quickTools .ql').length,
          yt: document.querySelectorAll('#quickYt .ql').length,
          blog: document.querySelectorAll('#quickBlog .ql').length,
          sns: document.querySelectorAll('#quickSns .ql').length,
          chips: document.querySelectorAll('#chips .chip').length,
          stations: document.querySelectorAll('.station').length,
          booth: document.querySelectorAll('.booth').length,
          kpi: document.querySelectorAll('.kpi').length,
          pcard: document.querySelectorAll('.pcard').length,
          fstep: document.querySelectorAll('.fstep').length,
          gxrows: document.querySelectorAll('.gx-tab tbody tr').length,
          guide: document.querySelectorAll('#guideList .gcard').length,
          stack: document.querySelectorAll('#stackList .tool').length,
          pipe: document.querySelectorAll('#pipeFlow .pnode').length,
          apprRows: document.querySelectorAll('.arow').length,
          lockHidden: document.getElementById('lockBody').hasAttribute('hidden'),
          dataLoaded: document.body.innerText.indexOf('37,774') >= 0 || document.body.innerText.indexOf('52,548') >= 0
        })""")
        for k, v in EXPECT[tag].items():
            chk(tag, c[k] == v, "%s = %d (기준 %d)" % (k, c[k], v))
        chk(tag, c["lockHidden"], "잠금 영역은 잠긴 채로 시작")
        chk(tag, c["dataLoaded"], "live-status 실측값 렌더(37,774/52,548)")

        # 승인 모달
        p.click(".tl[data-tl='appr']")
        p.wait_for_timeout(700)
        chk(tag, not p.evaluate("() => document.getElementById('apprModal').hasAttribute('hidden')"), "승인 모달 열림")
        chk(tag, p.evaluate("() => document.querySelectorAll('#apprModal .ditem').length") >= 1, "승인 항목 렌더")
        p.press("body", "Escape")
        p.wait_for_timeout(500)
        chk(tag, p.evaluate("() => document.getElementById('apprModal').hasAttribute('hidden')"), "승인 모달 닫힘(Esc)")

        # '28편 검수' 요약 → 미리보기 섹션으로 이동 + 강조
        p.click(".tl[data-tl='prev']")
        p.wait_for_timeout(1200)
        jump = p.evaluate("() => ({y: window.scrollY, flash: !!document.querySelector('.prev.kpi-flash, .prev.pv-flash')})")
        chk(tag, jump["y"] > 100 or jump["flash"], "'28편 검수' 요약 → 미리보기 섹션 이동/강조 (y=%d)" % jump["y"])

        # 멤버 패널 — 데스크톱은 무대 스테이션, 모바일은 멤버 칩
        p.locator(".station").first.click(timeout=15000, force=True)
        p.wait_for_timeout(700)
        pn = p.evaluate("() => ({open: document.body.classList.contains('panel-open'), name: (document.querySelector('#panel .p-head h3')||{}).textContent || '', kv: document.querySelectorAll('#panel .kv .row').length})")
        chk(tag, pn["open"] and len((pn["name"] or "").strip()) > 0 and pn["kv"] >= 2,
            "멤버 패널 열림 · '%s' · kv %d" % ((pn["name"] or "").strip(), pn["kv"]))
        p.press("body", "Escape")
        p.wait_for_timeout(400)

        # 결재라인 시뮬레이터 — 새 오더 시작 → 1단계 진행
        p.locator("#btnOrder").click()
        p.wait_for_timeout(1400)
        flow = p.evaluate("""() => ({run: document.querySelectorAll('.fstep.run').length,
          done: document.querySelectorAll('.fstep.done').length,
          auto: (document.getElementById('btnAuto')||{}).getAttribute ? document.getElementById('btnAuto').getAttribute('aria-pressed') : null})""")
        chk(tag, flow["run"] + flow["done"] >= 1, "결재라인 시뮬레이터 반응 (run %d / done %d)" % (flow["run"], flow["done"]))
        p.locator("#btnAuto").click()
        p.wait_for_timeout(400)
        chk(tag, p.evaluate("() => (document.getElementById('btnAuto')||{}).getAttribute('aria-pressed')") == "false", "자동 순환 토글 동작")
        p.locator("#btnAuto").click()
        p.wait_for_timeout(300)

        # 잠금 영역 — 틀린 비밀번호는 오류 문구로 끝나고 열리지 않는다
        p.locator("#lockPw").fill("wrong-test-pw")
        p.locator("#lockBtn").click()
        p.wait_for_timeout(1800)
        lk = p.evaluate("""() => ({msg: (document.getElementById('lockMsg')||{}).textContent || '',
          err: !!(document.getElementById('lockMsg')||{classList:{contains:()=>false}}).classList.contains('err'),
          hidden: document.getElementById('lockBody').hasAttribute('hidden'),
          btn: (document.getElementById('lockBtn')||{}).textContent || ''})""")
        chk(tag, lk["hidden"] and len(lk["msg"].strip()) > 0, "잠금 해제 실패 처리 '%s' · 본문 잠김 유지" % lk["msg"].strip()[:40])

        sw = p.evaluate("() => document.documentElement.scrollWidth")
        cw = p.evaluate("() => document.documentElement.clientWidth")
        chk(tag, sw <= cw + 1, "문서 가로 넘침 없음 (%d/%d)" % (sw, cw))
        chk(tag, not errs, "콘솔 에러 0건 %s" % (errs[:3] if errs else ""))
        chk(tag, not bad, "HTTP 4xx/5xx 0건 %s" % (bad[:3] if bad else ""))
        ctx.close()
    b.close()

fails = [r for r in R if not r[1]]
print("\nTOTAL %d · PASS %d · FAIL %d" % (len(R), len(R) - len(fails), len(fails)))
for f in fails:
    print("FAILED:", f[0], f[2])
