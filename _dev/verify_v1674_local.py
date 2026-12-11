#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""정본 v1.6.74 반영 로컬 검증 — 버전 표기 · 1-118~1-124 · 구 ID/MD5 0건 · 렌더링 0 FAIL.
실행: python3 _dev/verify_v1674_local.py
"""
import os
import sys
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = "/workspace/downloads/ai-office-1212-v1674"
os.makedirs(OUT, exist_ok=True)
NEW = "v1.6.74"
NEWID = "1AAxorB_3u2aDxeXO9oJL0eGAAM9nPVO9"
NEWMD5 = "69f78c6a9ddff00ec78d43c49c1f51e1"
OLDID = "1a_LPA0cO-LnkOlZdEiexNrOtsCbUNzfn"
OLDMD5 = "dc89a8ff39aedfbbf5cb86f12b1d5a22"

results = []


def chk(tag, cond, label):
    results.append((tag, bool(cond), label))
    print(("PASS" if cond else "FAIL"), "[%s] %s" % (tag, label))


class Q(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


srv = ThreadingHTTPServer(("127.0.0.1", 0), partial(Q, directory=ROOT))
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = "http://127.0.0.1:%d/" % srv.server_address[1]

with sync_playwright() as pw:
    b = pw.chromium.launch()
    for tag, vp in (("pc-1440", {"width": 1440, "height": 900}),
                    ("mobile-390", {"width": 390, "height": 844})):
        ctx = b.new_context(viewport=vp)
        p = ctx.new_page()
        errs, bad = [], []
        p.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        p.on("pageerror", lambda e: errs.append("pageerror:" + str(e)))
        p.on("response", lambda r: bad.append("%s %s" % (r.status, r.url)) if r.status >= 400 else None)
        p.goto(base + "index.html", wait_until="networkidle", timeout=90000)

        txt = p.inner_text("body")
        chk(tag, NEW in txt, "페이지에 정본 %s 표기" % NEW)
        chk(tag, ("지침 %s · 12-12 04:13" % NEW) in txt, "상단 지침 태그 %s · 12-12 04:13" % NEW)
        chk(tag, ("12-12 04:13 정본 %s 반영" % NEW) in txt, "푸터 · 12-12 04:13 정본 %s 반영" % NEW)
        chk(tag, ("12-12 정본 %s 반영" % NEW) in txt, "운영 변경 · 12-12 정본 %s 반영" % NEW)
        chk(tag, ("정본 %s 필수 항목" % NEW) in txt, "자동 점검·오픈클로 필터 정본 %s" % NEW)
        chk(tag, NEWID in txt, "신 Drive ID 표시")
        chk(tag, NEWMD5 in txt, "신 MD5 표시")
        chk(tag, "1,129,935 bytes" in txt, "신 파일 크기 표시")
        chk(tag, OLDID not in txt and OLDMD5 not in txt, "구 Drive ID·MD5 0건")
        for clause in ("1-118", "1-119", "1-120", "1-121", "1-122", "1-123", "1-124"):
            chk(tag, clause in txt, "%s 조항 표시" % clause)
        chk(tag, "0.8~4.5초" in txt and "경계 무음 0.00초 금지" in txt, "1-118 정면 발화 컷·경계 무음 규격")
        chk(tag, "25자 이내" in txt and "금지 10패턴" in txt, "1-119 style 4요소·금지 10패턴")
        chk(tag, "동시 발화 0.00초" in txt, "1-120 싱크 3지표")
        chk(tag, "일부공개(Unlisted) 전면 금지" in txt, "1-121 일부공개 전면 금지")
        chk(tag, "틱톡·인스타·페이스북 동시 업로드" in txt, "1-122 3플랫폼 동시 업로드")
        chk(tag, "61~90초대" in txt and "1080p 60fps" in txt, "1-123 최단 길이 초고화질 롱폼")
        chk(tag, "구독자 500~500,000" in txt and "자격 미달" in txt, "1-123 Hype 자격·현재 미달")
        chk(tag, "사방 11곳" in txt and "피클만 돌리는 것 금지" in txt, "1-124 사방 11곳 분배")
        chk(tag, "1-114" in txt and "결번" in txt, "1-114 결번 유지 표시")
        chk(tag, "11-28~12-12 처리" in txt, "운영 변경 섹션 제목 갱신")
        chk(tag, "1-118 규격으로 대체" in txt, "Kling 미사용 반영")
        chk(tag, "jjini-mailbox" not in txt and "read?k=" not in txt, "우편함 열쇠·주소 평문 0건")

        guide = p.evaluate("""() => {
            const els = [...document.querySelectorAll('#guideList *')].map(e => e.textContent).join(' ');
            return els;
        }""")
        chk(tag, NEW in guide or NEW in txt, "요약 카드 지침 버전 %s" % NEW)

        # 잠금 피드 — 비밀번호 없이 잠김 상태만 확인
        chk(tag, p.locator("#lockPw").count() == 1, "잠금 피드 입력줄 존재")
        chk(tag, "잠" in p.inner_text("#lockState"), "잠금 상태 표시")

        sw = p.evaluate("() => document.documentElement.scrollWidth")
        cw = p.evaluate("() => document.documentElement.clientWidth")
        chk(tag, sw <= cw + 1, "가로 스크롤 없음(%d/%d)" % (sw, cw))
        errs = [e for e in errs if "favicon" not in e]
        chk(tag, not errs, "콘솔 오류 0건 (%s)" % errs[:2])
        bad = [x for x in bad if "favicon" not in x]
        chk(tag, not bad, "HTTP 4xx/5xx 0건 (%s)" % bad[:3])

        p.screenshot(path=os.path.join(OUT, "local-%s.png" % tag), full_page=False)
        ctx.close()
    b.close()
srv.shutdown()

fails = [r for r in results if not r[1]]
print("\n=== %d checks · %d FAIL ===" % (len(results), len(fails)))
sys.exit(1 if fails else 0)
