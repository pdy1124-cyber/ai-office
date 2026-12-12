#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v7.2.2 라이브 검증 — 배포된 GitHub Pages 화면에서 직접 확인.

실제 팀 비밀번호는 쓰지 않는다. 잠금 해제 화면은 배포본 페이지·CSS·JS 그대로 두고
data/private-feed.enc.json 요청만 테스트 암호문으로 바꿔치기해 재현한다.
테스트 키는 전부 가짜(TESTKEY-…)다.
"""
import base64
import hashlib
import json
import os
import re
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
PW = "v722-live-preview-pass"
results = []

TEST_KEYS = [
    ("테스트 마스터", "TESTKEY-MAST-ER01-AAAA"),
    ("테스트 지인 A", "TESTKEY-GUES-TA01-BBBB"),
    ("테스트 지인 B", "TESTKEY-GUES-TB01-CCCC"),
]


def chk(tag, cond, label, extra=""):
    results.append((tag, bool(cond), label, extra))
    print(("PASS" if cond else "FAIL"), "[%s] %s %s" % (tag, label, extra))


def strip_key(s):
    return re.sub(r"[\s\-]", "", s.strip().upper())


def sha(s):
    return hashlib.sha256(s.encode()).hexdigest()


raw = json.dumps({
    "updated": "2026-12-12 20:20 KST (미리보기 피드)", "pinned": [],
    "feed": [{"t": "20:20", "from": "쩡이", "tag": "미리보기",
              "text": "잠금 해제 화면 미리보기용 임시 피드 — 저장소 암호문이 아닙니다."}],
    "ops": [],
    "vipKeys": [{"label": lab, "key": key, "note": "라이브 검증용 가짜 키"} for lab, key in TEST_KEYS],
}, ensure_ascii=False).encode()
salt, iv = secrets.token_bytes(16), secrets.token_bytes(12)
key = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=250000).derive(PW.encode())
BOX = json.dumps({"salt": base64.b64encode(salt).decode(), "iv": base64.b64encode(iv).decode(),
                  "ciphertext": base64.b64encode(AESGCM(key).encrypt(iv, raw, None)).decode()}).encode()

# 0) 배포 파일 정합성
idx = urllib.request.urlopen(BASE).read()
vip = urllib.request.urlopen(BASE + "vip-keys.json").read()
lo_idx = open(os.path.join(LOCAL, "index.html"), "rb").read()
lo_vip = open(os.path.join(LOCAL, "vip-keys.json"), "rb").read()
chk("live", hashlib.sha256(idx).hexdigest() == hashlib.sha256(lo_idx).hexdigest(),
    "라이브 index.html == 커밋본 (sha256)", hashlib.sha256(idx).hexdigest()[:12] + "…")
chk("live", hashlib.sha256(vip).hexdigest() == hashlib.sha256(lo_vip).hexdigest(),
    "라이브 vip-keys.json == 커밋본 (sha256)", hashlib.sha256(vip).hexdigest()[:12] + "…")
d = json.loads(vip)
chk("live", d["schema"] == "parklab-vip-keys/1" and d["algo"] == "SHA-256", "vip-keys.json 규격")
chk("live", len(d["grants"]) == 6, "라이브 grants 6건", str(len(d["grants"])))
chk("live", set(a["id"] for a in d["apps"]) == {"parklab-arcade", "sceneshot"}, "앱 id 2종")
chk("live", [a for a in d["apps"] if a["id"] == "sceneshot"][0]["package"] == "com.parklab.sceneshot",
    "씬샷 패키지명 com.parklab.sceneshot")
chk("live", d["event"]["name"] == "출시 기념 씬샷 PRO 50% OFF" and d["event"]["discount"] == 50, "이벤트 50% 표기")
chk("live", b"SSVIP-" not in idx, "라이브 index.html 평문 VIP 키 0건")
chk("live", b"SSVIP-" not in vip, "라이브 vip-keys.json 평문 VIP 키 0건")

with sync_playwright() as pw:
    b = pw.chromium.launch()
    for tag, vp, shot in (("live-pc", {"width": 1440, "height": 1000}, os.path.join(OUT, "ai-office-vip-live.png")),
                          ("live-390", {"width": 390, "height": 844}, os.path.join(OUT, "ai-office-vip-live-390.png"))):
        ctx = b.new_context(viewport=vp, permissions=["clipboard-read", "clipboard-write"])
        p = ctx.new_page()
        errs, bad = [], []
        p.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        p.on("pageerror", lambda e: errs.append("pageerror:" + str(e)))
        p.on("response", lambda r: bad.append("%s %s" % (r.status, r.url)) if r.status >= 400 else None)
        p.route("**/data/private-feed.enc.json", lambda r: r.fulfill(status=200, content_type="application/json", body=BOX))
        p.goto(BASE, wait_until="networkidle", timeout=90000)

        chk(tag, "Park Lab AI Office v7.2.2" in p.title(), "라이브 제목 v7.2.2", p.title()[:44])
        chk(tag, p.is_hidden("#plabSec") and p.is_hidden("#vipSec") and p.is_hidden("#vipVaultStep"),
            "잠금 전 세 섹션 숨김")
        chk(tag, "🎲 안전한 키 생성" not in p.inner_text("body"), "잠금 전 공개 영역에 키 UI 0건")
        chk(tag, all(k not in p.inner_text("body") for _, k in TEST_KEYS), "잠금 전 화면에 키 0건")
        chk(tag, p.eval_on_selector_all(".vip-vrow", "els => els.length") == 0, "잠금 전 보관함 줄 0건")
        sw = p.evaluate("() => document.documentElement.scrollWidth")
        cw = p.evaluate("() => document.documentElement.clientWidth")
        chk(tag, sw <= cw + 1, "잠금 상태 가로 넘침 0px", "%d/%d" % (sw, cw))

        p.fill("#lockPw", PW)
        p.press("#lockPw", "Enter")
        p.wait_for_selector("#plabSec", state="visible", timeout=25000)
        p.wait_for_timeout(1800)
        body = p.inner_text("#lockBody")
        chk(tag, "Park Lab 앱 현황" in body and "com.parklab.minigame3" in body, "라이브에서 Park Lab 현황 표시")
        chk(tag, "v1.0.2" in body, "아케이드 v1.0.2")
        chk(tag, "씬샷(SceneShot) AI 카메라" in body and "com.parklab.sceneshot" in body, "씬샷 카드·패키지명")
        chk(tag, "v1.2.0" in body, "씬샷 v1.2.0")
        chk(tag, "권한 모드" in body, "라이브에서 권한 모드 표시")
        chk(tag, "vip-keys.json" in p.inner_text("#vipStamp"), "라이브 vip-keys.json 로드", p.inner_text("#vipStamp"))
        chk(tag, "키 6건" in p.inner_text("#vipStamp"), "라이브 grants 6건 인식")

        # 0단계 보관함 — 피드에서 온 가짜 키 3개
        p.wait_for_selector(".vip-vrow", timeout=15000)
        n = p.eval_on_selector_all(".vip-vrow", "els => els.length")
        chk(tag, n == 3, "라이브 보관함 3줄", str(n))
        vt = p.inner_text("#vipVaultList")
        chk(tag, all(k in vt for _, k in TEST_KEYS), "라이브 보관함에 키 표시")
        chk(tag, vt.count("미등록") == 3, "가짜 키는 미등록 표기(실제 grants 와 불일치)")
        p.click('[data-vipkc="0"]')
        p.wait_for_timeout(300)
        chk(tag, p.evaluate("() => navigator.clipboard.readText()") == TEST_KEYS[0][1], "라이브 보관함 [복사] 동작")
        p.click("#vipVaultCopyAll")
        p.wait_for_timeout(300)
        clip = p.evaluate("() => navigator.clipboard.readText()")
        chk(tag, all(k in clip for _, k in TEST_KEYS), "라이브 6종 전체 복사")

        # 1단계 — 두 규격 해시
        p.click("#vipGen")
        k = p.input_value("#vipKeyIn")
        p.click("#vipHashBtn")
        p.wait_for_function("() => document.getElementById('vipHash').value.length === 64", timeout=10000)
        h = p.input_value("#vipHash")
        h2 = p.input_value("#vipHash2")
        chk(tag, h == sha(k.strip().upper()), "라이브 SHA-256 해시 일치(파이썬 대조)")
        chk(tag, h2 == sha(strip_key(k)) and h2 != h, "라이브 하이픈 제거형 해시 표시")

        # 목록 6건 표시 + 씬샷 규격 등록
        chk(tag, p.eval_on_selector_all("#vipList .vip-rowv", "els => els.length") == 6, "라이브 3단계 목록 6건")
        p.uncheck("#vipAppParkLab")
        p.check("#vipAppSceneShot")
        p.fill("#vipLabel", "라이브검증-씬샷")
        p.click("#vipAdd")
        p.wait_for_timeout(400)
        chk(tag, p.evaluate("() => VIP.data.grants.some(g => g.hash === document.getElementById('vipHash2').value)"),
            "라이브 씬샷 = 하이픈 제거형 등록")

        out = p.evaluate("() => vipExportText()")
        chk(tag, k not in out and all(x not in out for _, x in TEST_KEYS), "라이브 내보내기 JSON 평문 키 0건")
        chk(tag, json.loads(out)["event"]["prices"]["sceneshot"]["bundleAllInOne"] == 6700, "라이브 번들 가격 보존")

        sw2 = p.evaluate("() => document.documentElement.scrollWidth")
        cw2 = p.evaluate("() => document.documentElement.clientWidth")
        chk(tag, sw2 <= cw2 + 1, "해제 후 가로 넘침 0px", "%d/%d" % (sw2, cw2))
        chk(tag, len(errs) == 0, "JS 오류 0건", str(errs[:3]))
        net = [x for x in bad if "favicon" not in x]
        chk(tag, len(net) == 0, "4xx/5xx 0건", str(net[:3]))

        p.click("#lockAgain")
        p.wait_for_timeout(500)
        chk(tag, p.eval_on_selector_all(".vip-vrow", "els => els.length") == 0, "다시 잠그면 보관함 소거")
        chk(tag, all(x not in p.content() for _, x in TEST_KEYS), "잠근 뒤 DOM에 키 0건")

        # 스크린샷 — 잠금 해제 상태
        p.fill("#lockPw", PW)
        p.press("#lockPw", "Enter")
        p.wait_for_selector("#plabSec", state="visible", timeout=25000)
        p.wait_for_timeout(1500)
        p.evaluate("() => document.getElementById('vipSec').scrollIntoView({block:'start'})")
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
