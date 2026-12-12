#!/usr/bin/env python3
import json, base64, secrets
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from playwright.sync_api import sync_playwright

BASE = "https://pdy1124-cyber.github.io/ai-office/"
PW = "v720-live-preview-pass"
raw = json.dumps({"updated": "T", "pinned": [], "feed": [{"t":"09:20","from":"쩡이","tag":"미리보기","text":"미리보기 피드"}], "ops": []}).encode()
salt, iv = secrets.token_bytes(16), secrets.token_bytes(12)
key = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=250000).derive(PW.encode())
BOX = json.dumps({"salt": base64.b64encode(salt).decode(), "iv": base64.b64encode(iv).decode(),
                  "ciphertext": base64.b64encode(AESGCM(key).encrypt(iv, raw, None)).decode()}).encode()

with sync_playwright() as pw:
    b = pw.chromium.launch()
    p = b.new_page(viewport={"width": 1280, "height": 900})
    p.route("**/data/private-feed.enc.json", lambda r: r.fulfill(status=200, content_type="application/json", body=BOX))
    p.goto(BASE, wait_until="domcontentloaded")
    p.wait_for_timeout(2000)
    # 밝게 테마
    if p.query_selector("#themeToggle, .theme-toggle"):
        p.click("#themeToggle, .theme-toggle")
        p.wait_for_timeout(600)
    p.fill("#lockPw", PW); p.press("#lockPw", "Enter")
    p.wait_for_selector("#plabSec", state="visible", timeout=25000)
    p.wait_for_timeout(800)
    print("light:", p.evaluate("() => document.body.classList.contains('light')"))
    p.evaluate("() => document.getElementById('plabSec').scrollIntoView({block:'start'})")
    p.wait_for_timeout(500)
    p.screenshot(path="/workspace/work/ai-office-vip-preview-light.png")
    b.close()
