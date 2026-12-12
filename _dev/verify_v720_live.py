#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v7.2.0 라이브 검증 — 배포된 GitHub Pages 화면에서 직접 확인.

실제 팀 비밀번호는 쓰지 않는다. 잠금 해제 화면은 배포본 페이지·CSS·JS 그대로 두고
data/private-feed.enc.json 요청만 테스트 암호문으로 바꿔치기해 재현한다.
"""
import base64
import hashlib
import json
import os
import secrets
import sys
import urllib.request

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from playwright.sync_api import sync_playwright

BASE = "https://pdy1124-cyber.github.io/ai-office/"
LOCAL = "/workspace/work/ai-office"
OUT = "/workspace/work"
PW = "v720-live-preview-pass"
results = []


def chk(tag, cond, label, extra=""):
    results.append((tag, bool(cond), label, extra))
    print(("PASS" if cond else "FAIL"), "[%s] %s %s" % (tag, label, extra))


raw = json.dumps({"updated": "2026-12-12 09:20 KST (미리보기 피드)", "pinned": [],
                  "feed": [{"t": "09:20", "from": "쩡이", "tag": "미리보기",
                            "text": "잠금 해제 화면 미리보기용 임시 피드 — 저장소 암호문이 아닙니다."}],
                  "ops": []}, ensure_ascii=False).encode()
salt, iv = secrets.token_bytes(16), secrets.token_bytes(12)
key = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=250000).derive(PW.encode())
BOX = json.dumps({"salt": base64.b64encode(salt).decode(), "iv": base64.b64encode(iv).decode(),
                  "ciphertext": base64.b64encode(AESGCM(key).encrypt(iv, raw, None)).decode()}).encode()

# 0) 배포 파일 정합성
idx = urllib.request.urlopen(BASE).read()
vip = urllib.request.urlopen(BASE + "vip-keys.json").read()
lo_idx = open(os.path.join(LOCAL, "index.html"), "rb").read()
lo_vip = open(os.path.join(LOCAL, "vip-keys.json"), "rb").read()
chk("live", hashlib.sha256(idx).hexdigest() == hashlib.sha256(lo_idx).hexdigest(), "라이브 index.html == 커밋본 (sha256)")
chk("live", hashlib.sha256(vip).hexdigest() == hashlib.sha256(lo_vip).hexdigest(), "라이브 vip-keys.json == 커밋본 (sha256)")
d = json.loads(vip)
chk("live", d["algo"] == "SHA-256" and d["grants"] == [], "vip-keys.json 규격 · 초기 grants 0건")
chk("live", set(d["apps"][i]["id"] for i in range(2)) == {"parklab-arcade", "sceneshot"}, "앱 id 2종")

with sync_playwright() as pw:
    b = pw.chromium.launch()
    for tag, vp, shot in (("live-pc", {"width": 1440, "height": 1000}, os.path.join(OUT, "ai-office-vip-preview.png")),
                          ("live-390", {"width": 390, "height": 844}, os.path.join(OUT, "ai-office-vip-preview-390.png"))):
        ctx = b.new_context(viewport=vp, permissions=["clipboard-read", "clipboard-write"])
        p = ctx.new_page()
        errs, bad = [], []
        p.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        p.on("pageerror", lambda e: errs.append("pageerror:" + str(e)))
        p.on("response", lambda r: bad.append("%s %s" % (r.status, r.url)) if r.status >= 400 else None)
        p.route("**/data/private-feed.enc.json", lambda r: r.fulfill(status=200, content_type="application/json", body=BOX))
        p.goto(BASE, wait_until="networkidle", timeout=90000)

        chk(tag, "Park Lab AI Office v7.2.0" in p.title(), "라이브 제목 v7.2.0", p.title()[:40])
        chk(tag, p.is_hidden("#plabSec") and p.is_hidden("#vipSec"), "잠금 전 두 섹션 숨김")
        chk(tag, "🎲 안전한 키 생성" not in p.inner_text("body"), "잠금 전 공개 영역에 키 UI 0건")
        sw = p.evaluate("() => document.documentElement.scrollWidth")
        cw = p.evaluate("() => document.documentElement.clientWidth")
        chk(tag, sw <= cw + 1, "잠금 상태 가로 넘침 0px", "%d/%d" % (sw, cw))

        p.fill("#lockPw", PW)
        p.press("#lockPw", "Enter")
        p.wait_for_selector("#plabSec", state="visible", timeout=25000)
        p.wait_for_timeout(1500)
        body = p.inner_text("#lockBody")
        chk(tag, "Park Lab 앱 현황" in body and "com.parklab.minigame3" in body, "라이브에서 Park Lab 현황 표시")
        chk(tag, "씬샷(SceneShot) AI 카메라" in body, "라이브에서 씬샷 카드 표시")
        chk(tag, "권한 모드" in body, "라이브에서 권한 모드 표시")
        chk(tag, "vip-keys.json" in p.inner_text("#vipStamp"), "라이브 vip-keys.json 로드", p.inner_text("#vipStamp"))

        p.click("#vipGen")
        k = p.input_value("#vipKeyIn")
        p.click("#vipHashBtn")
        p.wait_for_function("() => document.getElementById('vipHash').value.length === 64", timeout=10000)
        h = p.input_value("#vipHash")
        chk(tag, h == hashlib.sha256(k.strip().upper().encode()).hexdigest(), "라이브 SHA-256 해시 일치(파이썬 대조)")
        out = p.evaluate("() => vipExportText()")
        chk(tag, k not in out, "라이브 내보내기 JSON에 평문 키 0건")

        sw2 = p.evaluate("() => document.documentElement.scrollWidth")
        cw2 = p.evaluate("() => document.documentElement.clientWidth")
        chk(tag, sw2 <= cw2 + 1, "해제 후 가로 넘침 0px", "%d/%d" % (sw2, cw2))
        chk(tag, len(errs) == 0, "JS 오류 0건", str(errs[:3]))
        net = [x for x in bad if "favicon" not in x]
        chk(tag, len(net) == 0, "4xx/5xx 0건", str(net[:3]))

        p.evaluate("() => document.getElementById('plabSec').scrollIntoView({block:'start'})")
        p.wait_for_timeout(600)
        p.screenshot(path=shot)
        chk(tag, os.path.exists(shot), "라이브 스크린샷", os.path.basename(shot))
        ctx.close()
    b.close()

fails = [r for r in results if not r[1]]
print("\n=== TOTAL %d · PASS %d · FAIL %d ===" % (len(results), len(results) - len(fails), len(fails)))
for r in fails:
    print("FAIL", r[0], r[2], r[3])
sys.exit(1 if fails else 0)
