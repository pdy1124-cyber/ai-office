#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v7.2.2 로컬 검증 — 잠금 영역 안 Park Lab 현황 · 권한 모드 · VIP 키 6종 보관함.

저장소 파일은 그대로 두고, 브라우저에서 data/private-feed.enc.json 요청만
테스트 암호문으로 바꿔치기해 잠금 해제 화면을 재현한다(실제 비밀번호 미사용).
테스트 키는 전부 가짜(TESTKEY-…)이며 저장소 파일에는 들어가지 않는다.
"""
import base64
import hashlib
import io
import json
import os
import re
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
PW = "v722-local-test-pass"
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


def make_box():
    plain = {
        "updated": "2026-12-12 20:10 KST (로컬 테스트 피드)",
        "pinned": ["로컬 검증용 임시 피드입니다 — 저장소 암호문이 아닙니다."],
        "feed": [
            {"t": "20:10", "from": "쩡이", "tag": "테스트", "text": "잠금 영역 렌더 확인용 1건"},
            {"t": "20:11", "from": "찌니", "tag": "테스트", "text": "잠금 영역 렌더 확인용 2건"},
        ],
        "ops": [{"k": "테스트", "v": "로컬", "d": "브라우저 route 로만 주입 — 커밋되지 않음"}],
        "notice": "로컬 하네스",
        "vipKeys": [{"label": lab, "key": key, "note": "로컬 테스트 키"} for lab, key in TEST_KEYS],
    }
    raw = json.dumps(plain, ensure_ascii=False, separators=(",", ":")).encode()
    salt, iv = secrets.token_bytes(16), secrets.token_bytes(12)
    key = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=250000).derive(PW.encode())
    ct = AESGCM(key).encrypt(iv, raw, None)
    return {"salt": base64.b64encode(salt).decode(), "iv": base64.b64encode(iv).decode(),
            "ciphertext": base64.b64encode(ct).decode()}


# ── 0) 정적 보안 검사 — 공개 파일에 평문 VIP 키 0건
IDX = io.open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
VIPJSON = io.open(os.path.join(ROOT, "vip-keys.json"), encoding="utf-8").read()
chk("static", "SSVIP-" not in IDX, "index.html 평문 VIP 키 0건")
chk("static", "SSVIP-" not in VIPJSON, "vip-keys.json 평문 VIP 키 0건")
chk("static", len(json.loads(VIPJSON)["grants"]) == 6, "vip-keys.json grants 6건")
chk("static", all(re.match(r"^[0-9a-f]{64}$", g["hash"]) for g in json.loads(VIPJSON)["grants"]),
    "grants 해시 전부 hex 64자")
chk("static", 'package": "com.parklab.sceneshot' in VIPJSON, "vip-keys.json 씬샷 패키지명")
chk("static", "TESTKEY-" not in IDX and "TESTKEY-" not in VIPJSON, "테스트 키가 저장소 파일에 없음")


class Q(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


srv = ThreadingHTTPServer(("127.0.0.1", 0), partial(Q, directory=ROOT))
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = "http://127.0.0.1:%d/" % srv.server_address[1]
BOX = json.dumps(make_box()).encode()

EXPECT_KEY_RE = r"^PLV-([A-HJ-NP-Z2-9]{4}-){4}[A-HJ-NP-Z2-9]{4}$"

# 보관함 대조용 — 테스트 키 3개 중 2개만 grants 에 있다고 가정(해시는 하이픈 제거형)
INJECT = [
    {"id": "vip-t01", "label": "테스트 마스터", "apps": ["sceneshot"], "hash": sha(strip_key(TEST_KEYS[0][1])),
     "status": "active", "issued": "2026-12-12", "revoked": None, "note": "로컬 테스트"},
    {"id": "vip-t02", "label": "테스트 지인 A", "apps": ["sceneshot"], "hash": sha(strip_key(TEST_KEYS[1][1])),
     "status": "active", "issued": "2026-12-12", "revoked": None, "note": "로컬 테스트"},
]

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

        # ── 잠금 전: 공개 영역에 팀/VIP UI·키 보관함 비노출
        txt = p.inner_text("body")
        chk(tag, "🎲 안전한 키 생성" not in txt, "잠금 전 공개 영역에 키 생성 UI 0건")
        chk(tag, "VIP 지인 이벤트" not in txt, "잠금 전 공개 영역에 이벤트 입력 UI 0건")
        chk(tag, "SHA-256 변환" not in txt, "잠금 전 공개 영역에 'SHA-256 변환' 0건")
        chk(tag, "VIP 키 6종 · 원클릭 복사" not in txt, "잠금 전 공개 영역에 키 보관함 0건")
        chk(tag, "키 직접 넣기" not in txt, "잠금 전 공개 영역에 키 입력 UI 0건")
        chk(tag, all(k not in txt for _, k in TEST_KEYS), "잠금 전 화면에 테스트 키 0건")
        chk(tag, p.is_hidden("#lockBody"), "잠금 전 #lockBody hidden")
        chk(tag, p.is_hidden("#vipSec") and p.is_hidden("#plabSec") and p.is_hidden("#vipVaultStep"),
            "잠금 전 세 섹션 비표시")
        chk(tag, p.evaluate("() => {var e=document.getElementById('plabSec'); return e.getBoundingClientRect().height===0 && e.getBoundingClientRect().width===0}"),
            "잠금 전 Park Lab 섹션 렌더 크기 0")
        chk(tag, p.evaluate("() => {var e=document.getElementById('vipGen'); return !e || e.getBoundingClientRect().width===0}"),
            "잠금 전 키 생성 버튼 클릭 불가 영역")
        chk(tag, p.evaluate("() => ['vipKeyIn','vipPlain','vipHash','vipHash2'].every(id => !document.getElementById(id) || !document.getElementById(id).value)"),
            "잠금 전 키 입력칸·출력칸 빈 값")
        chk(tag, p.eval_on_selector_all(".vip-vrow", "els => els.length") == 0, "잠금 전 보관함 줄 0건")

        # ── 잠금 해제
        p.fill("#lockPw", PW)
        p.press("#lockPw", "Enter")
        p.wait_for_selector("#plabSec", state="visible", timeout=20000)
        p.wait_for_timeout(1500)
        chk(tag, "열림" in p.inner_text("#lockState"), "잠금 해제 상태 표시")
        body = p.inner_text("#lockBody")
        chk(tag, "Park Lab 앱 현황" in body, "잠금 영역에 Park Lab 현황 표시")
        chk(tag, "com.parklab.minigame3" in body, "Park Lab 패키지명 표시")
        chk(tag, "v1.0.2" in body, "아케이드 v1.0.2 표기")
        chk(tag, "씬샷(SceneShot) AI 카메라" in body, "씬샷 카드 표시")
        chk(tag, "com.parklab.sceneshot" in body, "씬샷 패키지명 표시")
        chk(tag, "v1.2.0" in body, "씬샷 v1.2.0 표기")
        chk(tag, "apps/internaltest/4701586173153114571" in (p.get_attribute("#plabSec a[href*='internaltest']", "href") or ""),
            "씬샷 Play 내부 테스트 링크")
        chk(tag, "pub-6270704752377155" in body, "아케이드 AdMob 게시자 ID")
        chk(tag, "권한 모드" in body and "VIP 무료 보안키" in body, "권한 모드 섹션 표시")
        chk(tag, "vip-keys.json" in p.inner_text("#vipStamp"), "vip-keys.json 로드 표시",
            p.inner_text("#vipStamp"))
        chk(tag, "키 6건" in p.inner_text("#vipStamp"), "vip-keys.json grants 6건 인식")
        chk(tag, p.eval_on_selector_all('#vipList .vip-rowv', "els => els.length") == 6, "3단계 목록 6건 렌더")

        # ── 0단계 보관함 — 피드에서 온 키 3개 표시 + 해시 대조
        p.wait_for_selector(".vip-vrow", timeout=15000)
        n = p.eval_on_selector_all(".vip-vrow", "els => els.length")
        chk(tag, n == 3, "보관함 줄 3건(피드 vipKeys)", str(n))
        vt = p.inner_text("#vipVaultList")
        chk(tag, all(k in vt for _, k in TEST_KEYS), "보관함에 키 3개 평문 표시(잠금 해제 후)")
        chk(tag, vt.count("미등록") == 3, "주입 전 3건 모두 '미등록'", vt.count("미등록"))
        # 테스트 grants 2건 주입 — 실제 vip-keys.json 은 건드리지 않는다(브라우저 메모리만)
        p.evaluate("(gr) => { gr.forEach(function(g){ if (!VIP.data.grants.some(function(x){ return x.hash === g.hash; })) VIP.data.grants.push(g); }); vipRenderList(); }", INJECT)
        p.evaluate("() => vipRenderVault()")
        p.wait_for_timeout(600)
        vt = p.inner_text("#vipVaultList")
        base_grants = p.evaluate("() => VIP.data.grants.length")
        chk(tag, base_grants == 8, "vip-keys.json 6 + 테스트 2 = 8건", str(base_grants))
        chk(tag, vt.count("등록 · 사용") == 2, "grants 일치 2건 = '등록 · 사용'", vt.count("등록 · 사용"))
        chk(tag, vt.count("미등록") == 1, "grants 밖 1건 = '미등록'", vt.count("미등록"))
        chk(tag, "하이픈 제거" in vt, "해시 규격(하이픈 제거) 표시")
        chk(tag, p.eval_on_selector_all("[data-vipkc]", "els => els.length") == 3, "키마다 [복사] 버튼 1개씩")
        chk(tag, p.eval_on_selector_all("[data-vipkr]", "els => els.length") == 2, "일치한 키에만 [폐기] 버튼")

        # 줄 복사
        p.click('[data-vipkc="0"]')
        p.wait_for_timeout(300)
        clip = p.evaluate("() => navigator.clipboard.readText()")
        chk(tag, clip == TEST_KEYS[0][1], "보관함 첫 줄 [복사] = 그 키", clip[:12] + "…")
        p.click('[data-vipkc="2"]')
        p.wait_for_timeout(300)
        clip = p.evaluate("() => navigator.clipboard.readText()")
        chk(tag, clip == TEST_KEYS[2][1], "보관함 셋째 줄 [복사] = 그 키")

        # 전체 복사
        p.click("#vipVaultCopyAll")
        p.wait_for_timeout(300)
        clip = p.evaluate("() => navigator.clipboard.readText()")
        chk(tag, all(k in clip for _, k in TEST_KEYS) and clip.count("\n") == 2, "6종(전체) 복사 — 라벨+키 3줄")

        # 폐기/복구 — 보관함에서 바로
        p.click('[data-vipkr="0"]')
        p.wait_for_timeout(400)
        chk(tag, "폐기" in p.inner_text("#vipVaultList"), "보관함에서 폐기 반영")
        chk(tag, "폐기" in p.inner_text("#vipList"), "3단계 목록에도 폐기 반영")
        p.click('[data-vipkr="0"]')
        p.wait_for_timeout(400)
        chk(tag, "등록 · 사용" in p.inner_text("#vipVaultList"), "보관함에서 복구 반영")

        # ── 키 생성 → 두 규격 해시
        p.click("#vipGen")
        key = p.input_value("#vipKeyIn")
        chk(tag, re.match(EXPECT_KEY_RE, key) is not None, "생성 키 형식 PLV-XXXX-…", key[:9] + "…")
        p.click("#vipHashBtn")
        p.wait_for_function("() => document.getElementById('vipHash').value.length === 64", timeout=10000)
        h = p.input_value("#vipHash")
        exp = sha(key.strip().upper())
        chk(tag, h == exp, "SHA-256 해시 일치(파이썬 대조)", h[:12] + "…")
        chk(tag, re.match(r"^[0-9a-f]{64}$", h) is not None, "해시 소문자 hex 64자")
        h2 = p.input_value("#vipHash2")
        chk(tag, h2 == sha(strip_key(key)) and h2 != h, "하이픈 제거형 해시 별도 표시(씬샷 규격)", h2[:12] + "…")
        chk(tag, not p.is_hidden("#vipHash2Wrap"), "두 번째 해시 줄 표시")

        # ── 평문 키 복사 버튼
        p.click('[data-vipcopy="vipPlain"]')
        p.wait_for_timeout(300)
        clip = p.evaluate("() => navigator.clipboard.readText()")
        chk(tag, clip == key, "평문 키 원클릭 복사")
        p.click('[data-vipcopy="vipHash"]')
        p.wait_for_timeout(300)
        chk(tag, p.evaluate("() => navigator.clipboard.readText()") == h, "해시 원클릭 복사")

        # ── 목록 추가(아케이드=trim+대문자) / 폐기 / 복구
        before = p.eval_on_selector_all('#vipList .vip-rowv', "els => els.length")
        p.fill("#vipLabel", "VIP-로컬검증-01")
        p.fill("#vipNote", "로컬 하네스")
        p.click("#vipAdd")
        p.wait_for_timeout(400)
        lst = p.inner_text("#vipList")
        after = p.eval_on_selector_all('#vipList .vip-rowv', "els => els.length")
        chk(tag, after == before + 1, "키 목록에 1건 추가", "%d→%d" % (before, after))
        chk(tag, "VIP-로컬검증-01" in lst, "추가한 라벨 표시")
        chk(tag, h[:10] in lst and h[-4:] in lst, "목록에 해시 일부 표시")
        chk(tag, "Park Lab 3-in-1 아케이드" in lst, "적용 앱 표시")
        chk(tag, h not in p.inner_text("body"), "전체 해시는 목록에 그대로 노출하지 않음")

        # 씬샷 규격으로 넣으면 하이픈 제거형 해시가 등록된다
        p.check("#vipAppSceneShot")
        p.uncheck("#vipAppParkLab")
        p.fill("#vipLabel", "VIP-로컬검증-씬샷")
        p.click("#vipAdd")
        p.wait_for_timeout(400)
        has2 = p.evaluate("() => VIP.data.grants.some(g => g.hash === document.getElementById('vipHash2').value)")
        chk(tag, has2, "씬샷 선택 시 하이픈 제거형 해시로 등록")
        p.check("#vipAppParkLab")

        # ── 이벤트 할인가
        p.fill("#vipP_parklab-arcade_a", "1900")
        p.wait_for_timeout(250)
        chk(tag, "입력됨" in p.inner_text("#vipPriceState"), "할인가 입력 상태 반영")

        # ── 내보내기 JSON — 평문 0건, 받은 파일의 규격·가격 보존
        out = p.evaluate("() => vipExportText()")
        d = json.loads(out)
        chk(tag, d["algo"] == "SHA-256" and "trim+uppercase" in d["normalize"], "내보내기 규격 필드")
        chk(tag, "하이픈/공백 제거" in d["normalize"], "정규화 문구 보존(하이픈 제거 허용)")
        chk(tag, len(d["grants"]) == base_grants + 2, "내보내기 grants 6+테스트2+추가2건", str(len(d["grants"])))
        chk(tag, d["event"]["prices"]["parklab-arcade"]["adRemove"] == 1900, "내보내기 할인가 반영")
        chk(tag, d["event"]["prices"]["sceneshot"]["adRemove"] == 2900, "씬샷 광고 제거 가격 보존")
        chk(tag, d["event"]["prices"]["sceneshot"]["monthly"] == 2900 and d["event"]["prices"]["sceneshot"]["yearly"] == 19900
            and d["event"]["prices"]["sceneshot"]["bundleAllInOne"] == 6700, "씬샷 월·연·번들 가격 보존")
        chk(tag, d["event"].get("discount") == 50, "이벤트 할인율 50 보존")
        chk(tag, d["event"]["name"] == "출시 기념 씬샷 PRO 50% OFF", "이벤트 이름 보존")
        chk(tag, key not in out and "PLV-" not in out, "내보내기 JSON에 평문 키 0건")
        chk(tag, all(k not in out for _, k in TEST_KEYS), "내보내기 JSON에 보관함 키 0건")

        # 다운로드 동작
        try:
            with p.expect_download(timeout=8000) as dl:
                p.click("#vipDownload")
            dtext = io.open(dl.value.path(), encoding="utf-8").read()
            chk(tag, len(json.loads(dtext)["grants"]) == base_grants + 2, "다운로드 vip-keys.json grants 수 일치")
            chk(tag, key not in dtext and all(k not in dtext for _, k in TEST_KEYS), "다운로드 파일에 평문 키 0건")
        except Exception as e:
            chk(tag, False, "다운로드 동작", str(e)[:80])

        # ── 보관함 직접 넣기(이번 화면에서만)
        p.evaluate("() => vipClearVault()")
        p.wait_for_timeout(200)
        chk(tag, not p.is_hidden("#vipVaultPaste") and p.eval_on_selector_all(".vip-vrow", "els => els.length") == 0,
            "보관함 비면 직접 넣기 표시")
        p.evaluate("() => { var d = document.getElementById('vipVaultPaste'); if (d) d.open = true; }")
        p.fill("#vipVaultIn", TEST_KEYS[0][1] + "\n" + TEST_KEYS[1][1])
        p.click("#vipVaultSet")
        p.wait_for_timeout(600)
        chk(tag, p.eval_on_selector_all(".vip-vrow", "els => els.length") == 2, "직접 넣기 → 보관함 2줄")
        chk(tag, "등록 · 사용" in p.inner_text("#vipVaultList"), "직접 넣은 키도 해시 대조")

        # ── 가로 넘침 · 오류
        sw = p.evaluate("() => document.documentElement.scrollWidth")
        cw = p.evaluate("() => document.documentElement.clientWidth")
        chk(tag, sw <= cw + 1, "가로 넘침 0px", "%d/%d" % (sw, cw))
        chk(tag, len(errs) == 0, "JS 콘솔·런타임 오류 0건", str(errs[:3]))
        net = [x for x in bad if "favicon" not in x]
        chk(tag, len(net) == 0, "네트워크 4xx/5xx 0건", str(net[:3]))

        # ── 다시 잠그기 → 평문 소거
        p.click("#lockAgain")
        p.wait_for_timeout(500)
        chk(tag, p.is_hidden("#lockBody"), "다시 잠그기 → 본문 숨김")
        chk(tag, p.input_value("#vipPlain") == "" and p.input_value("#vipKeyIn") == "", "잠그면 평문 키 소거")
        chk(tag, p.eval_on_selector_all(".vip-vrow", "els => els.length") == 0, "잠그면 보관함 줄 소거")
        chk(tag, all(k not in p.content() for _, k in TEST_KEYS), "잠근 뒤 DOM에 키 0건")
        chk(tag, "🎲 안전한 키 생성" not in p.inner_text("body"), "잠근 뒤 공개 영역에 키 UI 복귀 0건")

        # 스크린샷(잠금 해제 상태) — 보관함이 실제처럼 '등록 · 사용 / 미등록'으로 섮인 모습
        p.fill("#lockPw", PW)
        p.press("#lockPw", "Enter")
        p.wait_for_selector("#plabSec", state="visible", timeout=20000)
        p.wait_for_timeout(1500)
        p.evaluate("(gr) => { gr.forEach(function(g){ if (!VIP.data.grants.some(function(x){ return x.hash === g.hash; })) VIP.data.grants.push(g); }); vipRenderList(); }", INJECT)
        p.evaluate("() => vipRenderVault()")
        p.wait_for_timeout(800)
        p.evaluate("() => document.getElementById('plabSec').scrollIntoView({block:'start'})")
        p.wait_for_timeout(500)
        p.screenshot(path=shot.replace(".png", "-plab.png"), full_page=False)
        p.evaluate("() => document.getElementById('vipSec').scrollIntoView({block:'start'})")
        p.wait_for_timeout(500)
        p.screenshot(path=shot, full_page=False)
        el = p.query_selector("#vipSec")
        el.screenshot(path=shot.replace(".png", "-section.png"))
        chk(tag, os.path.exists(shot), "스크린샷 저장", os.path.basename(shot))
        ctx.close()
    b.close()

fails = [r for r in results if not r[1]]
print("\n=== TOTAL %d · PASS %d · FAIL %d ===" % (len(results), len(results) - len(fails), len(fails)))
for r in fails:
    print("FAIL", r[0], r[2], r[3])
sys.exit(1 if fails else 0)
