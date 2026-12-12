#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v7.2.0 로컬 검증 — 잠금 영역 안 Park Lab 현황 · VIP 권한 모드.

저장소 파일은 그대로 두고, 브라우저에서 data/private-feed.enc.json 요청만
테스트 암호문으로 바꿔치기해 잠금 해제 화면을 재현한다(실제 비밀번호 미사용).
"""
import base64
import hashlib
import io
import json
import os
import secrets
import sys
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = "/workspace/work"
SHOT = os.path.join(OUT, "ai-office-vip-preview.png")
SHOT_MOBILE = os.path.join(OUT, "ai-office-vip-preview-390.png")
PW = "v720-local-test-pass"
results = []


def chk(tag, cond, label, extra=""):
    results.append((tag, bool(cond), label, extra))
    print(("PASS" if cond else "FAIL"), "[%s] %s %s" % (tag, label, extra))


def make_box():
    plain = {
        "updated": "2026-12-12 08:30 KST (로컬 테스트 피드)",
        "pinned": ["로컬 검증용 임시 피드입니다 — 저장소 암호문이 아닙니다."],
        "feed": [
            {"t": "08:30", "from": "쩡이", "tag": "테스트", "text": "잠금 영역 렌더 확인용 1건"},
            {"t": "08:31", "from": "찌니", "tag": "테스트", "text": "잠금 영역 렌더 확인용 2건"},
        ],
        "ops": [{"k": "테스트", "v": "로컬", "d": "브라우저 route 로만 주입 — 커밋되지 않음"}],
        "notice": "로컬 하네스",
    }
    raw = json.dumps(plain, ensure_ascii=False, separators=(",", ":")).encode()
    salt, iv = secrets.token_bytes(16), secrets.token_bytes(12)
    key = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=250000).derive(PW.encode())
    ct = AESGCM(key).encrypt(iv, raw, None)
    return {"salt": base64.b64encode(salt).decode(), "iv": base64.b64encode(iv).decode(),
            "ciphertext": base64.b64encode(ct).decode()}


class Q(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


srv = ThreadingHTTPServer(("127.0.0.1", 0), partial(Q, directory=ROOT))
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = "http://127.0.0.1:%d/" % srv.server_address[1]
BOX = json.dumps(make_box()).encode()

EXPECT_KEY_RE = r"^PLV-([A-HJ-NP-Z2-9]{4}-){4}[A-HJ-NP-Z2-9]{4}$"

with sync_playwright() as pw:
    b = pw.chromium.launch()
    for tag, vp, shot in (("pc-1440", {"width": 1440, "height": 1000}, SHOT),
                          ("mobile-390", {"width": 390, "height": 844}, SHOT_MOBILE)):
        ctx = b.new_context(viewport=vp, permissions=["clipboard-read", "clipboard-write"])
        p = ctx.new_page()
        errs, bad = [], []
        p.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        p.on("pageerror", lambda e: errs.append("pageerror:" + str(e)))
        p.on("response", lambda r: bad.append("%s %s" % (r.status, r.url)) if r.status >= 400 else None)

        def route_feed(route):
            if "private-feed.enc.json" in route.request.url:
                return route.fulfill(status=200, content_type="application/json", body=BOX)
            return route.continue_()

        p.route("**/private-feed.enc.json", route_feed)
        p.goto(BASE + "index.html", wait_until="networkidle", timeout=90000)

        # ── 잠금 전: 공개 영역에 팀/VIP UI 비노출 (변경 이력 문구는 공개 설명이라 제외하고 'UI'를 본다)
        txt = p.inner_text("body")
        chk(tag, "🎲 안전한 키 생성" not in txt, "잠금 전 공개 영역에 키 생성 UI 0건")
        chk(tag, "VIP 지인 이벤트" not in txt, "잠금 전 공개 영역에 이벤트 입력 UI 0건")
        chk(tag, "SHA-256 변환" not in txt, "잠금 전 공개 영역에 'SHA-256 변환' 0건")
        chk(tag, p.is_hidden("#lockBody"), "잠금 전 #lockBody hidden")
        chk(tag, p.is_hidden("#vipSec") and p.is_hidden("#plabSec"), "잠금 전 두 섹션 비표시")
        chk(tag, p.evaluate("() => {var e=document.getElementById('plabSec'); return e.getBoundingClientRect().height===0 && e.getBoundingClientRect().width===0}"),
            "잠금 전 Park Lab 섹션 렌더 크기 0")
        chk(tag, p.evaluate("() => {var e=document.getElementById('vipGen'); return !e || e.getBoundingClientRect().width===0}"),
            "잠금 전 키 생성 버튼 클릭 불가 영역")
        # 잠금 전에는 평문 키 입력칸도 비어 있어야 한다(값에 실제 키가 남지 않음)
        chk(tag, p.evaluate("() => ['vipKeyIn','vipPlain','vipHash'].every(id => !document.getElementById(id) || !document.getElementById(id).value)"),
            "잠금 전 키 입력칸·출력칸 빈 값")

        # ── 잠금 해제
        p.fill("#lockPw", PW)
        p.press("#lockPw", "Enter")
        p.wait_for_selector("#plabSec", state="visible", timeout=20000)
        p.wait_for_timeout(1200)
        chk(tag, "열림" in p.inner_text("#lockState"), "잠금 해제 상태 표시")
        body = p.inner_text("#lockBody")
        chk(tag, "Park Lab 앱 현황" in body, "잠금 영역에 Park Lab 현황 표시")
        chk(tag, "com.parklab.minigame3" in body, "Park Lab 패키지명 표시")
        chk(tag, "씬샷(SceneShot) AI 카메라" in body, "씬샷 카드 표시")
        chk(tag, "미확인" in body, "씬샷 미확인 표기")
        chk(tag, "권한 모드" in body and "VIP 무료 보안키" in body, "권한 모드 섹션 표시")
        chk(tag, "vip-keys.json" in p.inner_text("#vipStamp"), "vip-keys.json 로드 표시",
            p.inner_text("#vipStamp"))

        # ── 키 생성 → 해시
        p.click("#vipGen")
        key = p.input_value("#vipKeyIn")
        chk(tag, __import__("re").match(EXPECT_KEY_RE, key) is not None, "생성 키 형식 PLV-XXXX-…", key[:9] + "…")
        p.click("#vipHashBtn")
        p.wait_for_function("() => document.getElementById('vipHash').value.length === 64", timeout=10000)
        h = p.input_value("#vipHash")
        exp = hashlib.sha256(key.strip().upper().encode()).hexdigest()
        chk(tag, h == exp, "SHA-256 해시 일치(파이썬 대조)", h[:12] + "…")
        chk(tag, __import__("re").match(r"^[0-9a-f]{64}$", h) is not None, "해시 소문자 hex 64자")

        # ── 평문 키 복사 버튼이 평문을, 해시 버튼이 해시를 복사
        p.click('[data-vipcopy="vipPlain"]')
        p.wait_for_timeout(300)
        clip = p.evaluate("() => navigator.clipboard.readText()")
        chk(tag, clip == key, "평문 키 원클릭 복사")
        p.click('[data-vipcopy="vipHash"]')
        p.wait_for_timeout(300)
        clip2 = p.evaluate("() => navigator.clipboard.readText()")
        chk(tag, clip2 == h, "해시 원클릭 복사")

        # ── 목록 추가 / 폐기 / 복구 / 삭제
        p.fill("#vipLabel", "VIP-로컬검증-01")
        p.fill("#vipNote", "로컬 하네스")
        p.click("#vipAdd")
        p.wait_for_timeout(300)
        lst = p.inner_text("#vipList")
        chk(tag, "VIP-로컬검증-01" in lst, "키 목록에 라벨 추가")
        chk(tag, h[:10] in lst and h[-4:] in lst, "목록에 해시 일부 표시")
        chk(tag, "Park Lab 3-in-1 아케이드" in lst, "적용 앱 표시")
        chk(tag, h not in p.inner_text("body"), "전체 해시는 목록에 그대로 노출하지 않음")
        p.click('[data-viprev="0"]')
        p.wait_for_timeout(200)
        chk(tag, "폐기" in p.inner_text("#vipList"), "폐기 상태 표시")
        p.click('[data-viprev="0"]')
        p.wait_for_timeout(200)
        chk(tag, "사용" in p.inner_text("#vipList"), "복구 상태 표시")

        # ── 이벤트 할인가
        p.fill("#vipP_parklab-arcade_a", "1900")
        p.wait_for_timeout(200)
        chk(tag, "입력됨" in p.inner_text("#vipPriceState"), "할인가 입력 상태 반영")

        # ── 내보내기 JSON — 평문 키 0건, 해시만
        out = p.evaluate("() => vipExportText()")
        d = json.loads(out)
        chk(tag, d["algo"] == "SHA-256" and d["normalize"] == "trim+uppercase", "내보내기 규격 필드")
        chk(tag, len(d["grants"]) == 1 and d["grants"][0]["hash"] == h, "내보내기 해시 일치")
        chk(tag, d["event"]["prices"]["parklab-arcade"]["adRemove"] == 1900, "내보내기 할인가 반영")
        chk(tag, key not in out, "내보내기 JSON에 평문 키 0건")
        chk(tag, "PLV-" not in out, "내보내기 JSON에 키 형식 문자열 0건")
        chk(tag, d["event"]["prices"]["sceneshot"]["adRemove"] is None, "미정 가격은 null 유지")

        # 다운로드 동작
        try:
            with p.expect_download(timeout=8000) as dl:
                p.click("#vipDownload")
            dpath = dl.value.path()
            dtext = io.open(dpath, encoding="utf-8").read()
            chk(tag, json.loads(dtext)["grants"][0]["hash"] == h, "다운로드 vip-keys.json 해시 일치")
            chk(tag, key not in dtext, "다운로드 파일에 평문 키 0건")
        except Exception as e:
            chk(tag, False, "다운로드 동작", str(e)[:80])

        # ── 가로 넘침 · 오류
        sw = p.evaluate("() => document.documentElement.scrollWidth")
        cw = p.evaluate("() => document.documentElement.clientWidth")
        chk(tag, sw <= cw + 1, "가로 넘침 0px", "%d/%d" % (sw, cw))
        chk(tag, len(errs) == 0, "JS 콘솔·런타임 오류 0건", str(errs[:3]))
        net = [x for x in bad if "favicon" not in x]
        chk(tag, len(net) == 0, "네트워크 4xx/5xx 0건", str(net[:3]))

        # ── 다시 잠그기 → 평문 소거
        p.click("#lockAgain")
        p.wait_for_timeout(400)
        chk(tag, p.is_hidden("#lockBody"), "다시 잠그기 → 본문 숨김")
        chk(tag, p.input_value("#vipPlain") == "" and p.input_value("#vipKeyIn") == "", "잠그면 평문 키 소거")
        chk(tag, "🎲 안전한 키 생성" not in p.inner_text("body"), "잠근 뒤 공개 영역에 키 UI 복귀 0건")

        # 스크린샷(잠금 해제 상태)
        p.fill("#lockPw", PW)
        p.press("#lockPw", "Enter")
        p.wait_for_selector("#plabSec", state="visible", timeout=20000)
        p.wait_for_timeout(1500)
        el = p.query_selector("#lockBody")
        p.evaluate("() => document.getElementById('lockBody').scrollIntoView({block:'start'})")
        p.wait_for_timeout(500)
        p.screenshot(path=shot, full_page=False)
        el.screenshot(path=shot.replace(".png", "-section.png"))
        chk(tag, os.path.exists(shot), "스크린샷 저장", os.path.basename(shot))
        ctx.close()
    b.close()

fails = [r for r in results if not r[1]]
print("\n=== TOTAL %d · PASS %d · FAIL %d ===" % (len(results), len(results) - len(fails), len(fails)))
for r in fails:
    print("FAIL", r[0], r[2], r[3])
sys.exit(1 if fails else 0)
