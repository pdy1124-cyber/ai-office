#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v7.2.0 왕복 검증 — 내보낸 vip-keys.json 을 다시 넣으면 그대로 읽히는가.

1) 파이썬이 만든 vip-keys.json(해시 1건 · 폐기 1건 · 가격 입력)을 임시 사본에 두고
2) 잠금 해제 후 목록·가격이 그대로 보이는지, 폐기/복구가 상태로 반영되는지 확인
3) 브라우저에서 내보낸 JSON을 다시 파일로 넣어 재로딩 → 값 보존 확인
"""
import base64
import hashlib
import json
import os
import secrets
import shutil
import sys
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from playwright.sync_api import sync_playwright

SRC = "/workspace/work/ai-office"
DEST = "/workspace/work/_v720_round"
PW = "v720-round-pass"
results = []


def chk(tag, cond, label, extra=""):
    results.append((tag, bool(cond), label, extra))
    print(("PASS" if cond else "FAIL"), "[%s] %s %s" % (tag, label, extra))


def box():
    raw = json.dumps({"updated": "왕복 테스트", "pinned": [], "feed": [], "ops": []}).encode()
    salt, iv = secrets.token_bytes(16), secrets.token_bytes(12)
    k = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=250000).derive(PW.encode())
    return json.dumps({"salt": base64.b64encode(salt).decode(), "iv": base64.b64encode(iv).decode(),
                       "ciphertext": base64.b64encode(AESGCM(k).encrypt(iv, raw, None)).decode()}).encode()


if os.path.isdir(DEST):
    shutil.rmtree(DEST)
os.makedirs(DEST)
shutil.copy(os.path.join(SRC, "index.html"), DEST)
shutil.copytree(os.path.join(SRC, "assets"), os.path.join(DEST, "assets"), dirs_exist_ok=True)
shutil.copytree(os.path.join(SRC, "data"), os.path.join(DEST, "data"), dirs_exist_ok=True)

KEY_A = "PLV-AAAA-BBBB-CCCC-DDDD-EEEE"
KEY_B = "PLV-ZZZZ-YYYY-XXXX-WWWW-VVVV"
HASH_A = hashlib.sha256(KEY_A.encode()).hexdigest()
HASH_B = hashlib.sha256(KEY_B.encode()).hexdigest()
seed = {
    "schema": "parklab-vip-keys/1",
    "updated": "2026-12-12T09:00:00+09:00",
    "algo": "SHA-256",
    "normalize": "trim+uppercase",
    "apps": [{"id": "parklab-arcade", "name": "Park Lab 3-in-1 아케이드", "package": "com.parklab.minigame3"},
             {"id": "sceneshot", "name": "씬샷(SceneShot) AI 카메라", "package": None}],
    "event": {"name": "왕복 이벤트", "starts": "2026-12-12", "ends": "2026-12-31", "currency": "KRW",
              "prices": {"parklab-arcade": {"adRemove": 1900, "fullUnlock": 4900, "note": "테스트"},
                          "sceneshot": {"adRemove": None, "fullUnlock": None, "note": "가격 미정"}}},
    "grants": [
        {"id": "vip-01", "label": "VIP-왕복-01", "apps": ["parklab-arcade"], "hash": HASH_A,
         "status": "active", "issued": "2026-12-12", "revoked": None, "note": "테스트"},
        {"id": "vip-02", "label": "VIP-왕복-02", "apps": ["parklab-arcade", "sceneshot"], "hash": HASH_B,
         "status": "revoked", "issued": "2026-12-11", "revoked": "2026-12-12", "note": ""},
        # 평문 키를 실수로 넣은 항목 — 읽을 때 버려져야 한다
        {"id": "vip-03", "label": "실수", "apps": ["parklab-arcade"], "hash": KEY_A, "status": "active",
         "issued": "2026-12-12", "revoked": None, "note": "평문"},
    ],
}
with open(os.path.join(DEST, "vip-keys.json"), "w", encoding="utf-8") as f:
    json.dump(seed, f, ensure_ascii=False, indent=2)


class Q(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


srv = ThreadingHTTPServer(("127.0.0.1", 0), partial(Q, directory=DEST))
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = "http://127.0.0.1:%d/" % srv.server_address[1]
BOX = box()

with sync_playwright() as pw:
    b = pw.chromium.launch()
    p = b.new_page(viewport={"width": 1280, "height": 900})
    errs = []
    p.on("pageerror", lambda e: errs.append(str(e)))
    p.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    p.route("**/data/private-feed.enc.json", lambda r: r.fulfill(status=200, content_type="application/json", body=BOX))
    p.goto(BASE, wait_until="domcontentloaded")
    p.wait_for_timeout(1500)
    p.fill("#lockPw", PW)
    p.press("#lockPw", "Enter")
    p.wait_for_selector("#plabSec", state="visible", timeout=20000)
    p.wait_for_timeout(800)

    lst = p.inner_text("#vipList")
    chk("round", "VIP-왕복-01" in lst and "VIP-왕복-02" in lst, "불러온 목록 라벨 2건")
    chk("round", "실수" not in lst, "평문을 담은 잘못된 항목은 버림")
    chk("round", p.inner_text("#vipCount").startswith("2건"), "건수 2건(사용 1 / 폐기 1)", p.inner_text("#vipCount"))
    chk("round", "폐기" in lst and "사용" in lst, "상태 표시(사용/폐기)")
    chk("round", p.input_value("#vipP_parklab-arcade_a") == "1900", "가격 adRemove 1900 복원")
    chk("round", p.input_value("#vipP_parklab-arcade_f") == "4900", "가격 fullUnlock 4900 복원")
    chk("round", p.input_value("#vipEventName") == "왕복 이벤트", "이벤트 이름 복원")
    chk("round", p.input_value("#vipEventEnd") == "2026-12-31", "이벤트 종료일 복원")
    chk("round", p.input_value("#vipP_sceneshot_a") == "", "미정 가격은 빈 칸")

    # 폐기 → 복구 → 내보내기 → 재적재
    p.click('[data-viprev="0"]')
    p.wait_for_timeout(200)
    out = json.loads(p.evaluate("() => vipExportText()"))
    chk("round", out["grants"][0]["status"] == "revoked" and out["grants"][0]["revoked"], "폐기 상태가 내보내기에 반영")
    chk("round", len(out["grants"]) == 2, "내보내기 grants 2건(잘못된 항목 제외)")
    chk("round", all(len(g["hash"]) == 64 for g in out["grants"]), "해시 64자 유지")
    with open(os.path.join(DEST, "vip-keys.json"), "w", encoding="utf-8") as f:
        f.write(p.evaluate("() => vipExportText()"))

    p.reload(wait_until="domcontentloaded")
    p.wait_for_timeout(1200)
    p.fill("#lockPw", PW)
    p.press("#lockPw", "Enter")
    p.wait_for_selector("#plabSec", state="visible", timeout=20000)
    p.wait_for_timeout(700)
    lst2 = p.inner_text("#vipList")
    chk("round", "VIP-왕복-01" in lst2 and "폐기" in lst2, "재적재 후 폐기 상태 보존")
    chk("round", p.input_value("#vipP_parklab-arcade_a") == "1900", "재적재 후 가격 보존")
    chk("round", len(errs) == 0, "오류 0건", str(errs[:3]))
    b.close()

fails = [r for r in results if not r[1]]
print("\n=== TOTAL %d · PASS %d · FAIL %d ===" % (len(results), len(results) - len(fails), len(fails)))
sys.exit(1 if fails else 0)
