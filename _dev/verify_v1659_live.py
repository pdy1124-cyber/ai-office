#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""라이브 검증 — 정본 v1.6.59 표기 · 1-64(K-0·M) · 잠금 피드 28건 · 0 FAIL.
사용: AI_OFFICE_FEED_PASSWORD=... python3 _dev/verify_v1659_live.py
"""
import os
import sys

from playwright.sync_api import sync_playwright

BASE = "https://pdy1124-cyber.github.io/ai-office/"
OUT = "/workspace/downloads/ai-office-1206-v1659-live"
os.makedirs(OUT, exist_ok=True)
PW = os.environ["AI_OFFICE_FEED_PASSWORD"]
NEW = "v1.6.59"
STALE = "지침 v1.6.57"
results = []


def chk(tag, cond, label):
    results.append((tag, bool(cond), label))
    print(("PASS" if cond else "FAIL"), "[%s] %s" % (tag, label))


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for tag, vp in (("pc-1920", {"width": 1920, "height": 1080}),
                    ("pc-1440", {"width": 1440, "height": 900}),
                    ("mobile-390", {"width": 390, "height": 844})):
        ctx = b.new_context(viewport=vp)
        p = ctx.new_page()
        errs, bad = [], []
        p.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        p.on("pageerror", lambda e: errs.append("pageerror:" + str(e)))
        p.on("response", lambda r: bad.append("%s %s" % (r.status, r.url)) if r.status >= 400 else None)
        p.goto(BASE + "index.html", wait_until="networkidle", timeout=120000)
        txt = p.inner_text("body")
        chk(tag, NEW in txt, "index · 정본 %s 표기" % NEW)
        chk(tag, STALE not in txt, "index · 구 지침 태그(%s) 0건" % STALE)
        chk(tag, "지침 %s" % NEW in txt, "index · 상단 지침 태그 %s" % NEW)
        chk(tag, "12-06 08:15 정본 %s 반영" % NEW in txt, "index · 12-06 08:15 정본 %s 반영" % NEW)
        chk(tag, "1-64" in txt and "제미나이 무료 등급 4종" in txt, "index · 1-64 제미나이 무료 4종")
        chk(tag, "17:00 KST" in txt, "index · 한도 초기화 17:00 KST")
        chk(tag, "K-0" in txt and "현행 공정 유지" in txt, "index · K-0 현행 공정 유지")
        chk(tag, "M 업로드" in txt.replace("`M` ", "M ") or "동시 공유" in txt, "index · M 업로드 링크 동시 공유")
        gv = p.evaluate("() => (window.DATA && window.DATA.guideVer) || ''")
        chk(tag, gv == NEW, "index · DATA.guideVer = %s (%s)" % (NEW, gv))
        sw, cw = p.evaluate("() => [document.documentElement.scrollWidth, document.documentElement.clientWidth]")
        chk(tag, sw <= cw + 1, "index · 가로 스크롤 없음(%d/%d)" % (sw, cw))

        if tag in ("pc-1920", "mobile-390"):
            p.fill("#lockPw", PW)
            p.press("#lockPw", "Enter")
            p.wait_for_timeout(5000)
            body = p.inner_text("#lockBody")
            chk(tag, "28건" in body, "잠금 피드 28건")
            chk(tag, "정본 %s" % NEW in body, "잠금 피드 제작 기준 정본 %s" % NEW)
            chk(tag, "2026-12-06 08:15 KST" in body, "잠금 피드 갱신 시각")
            chk(tag, "K-0" in body, "잠금 피드 K-0 반영")

        for page in ("deals.html", "links.html", "shorts.html"):
            p2 = ctx.new_page()
            e2 = []
            p2.on("pageerror", lambda e: e2.append(str(e)))
            p2.goto(BASE + page, wait_until="networkidle", timeout=120000)
            chk(tag, not [x for x in e2 if "favicon" not in x], "%s · 페이지 오류 0건" % page)
            p2.close()

        errs = [e for e in errs if "favicon" not in e]
        chk(tag, not errs, "index · 콘솔 오류 0건 (%s)" % errs[:2])
        bad = [x for x in bad if "favicon" not in x]
        chk(tag, not bad, "index · HTTP 4xx/5xx 0건 (%s)" % bad[:3])
        p.screenshot(path=os.path.join(OUT, "live-%s.png" % tag), full_page=False)
        ctx.close()
    b.close()

fails = [r for r in results if not r[1]]
print("\n=== %d checks · %d FAIL ===" % (len(results), len(fails)))
sys.exit(1 if fails else 0)
