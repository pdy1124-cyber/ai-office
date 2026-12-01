"""deals.html 390px 모바일 렌더 캡처 + OG 썸네일 생성"""
import os, sys, json
from playwright.sync_api import sync_playwright
from PIL import Image

ROOT = os.path.abspath('.')
SHOT_DIR = '_dev/_deals_preview'
os.makedirs(SHOT_DIR, exist_ok=True)
URL = 'file://' + os.path.join(ROOT, 'deals.html')

with sync_playwright() as p:
    b = p.chromium.launch()
    # 1) 390px 모바일 캡처 (원본 스샷과 같은 배율대)
    pg = b.new_page(viewport={'width': 390, 'height': 844}, device_scale_factor=2.77)
    pg.goto(URL)
    pg.wait_for_timeout(400)
    pg.screenshot(path=os.path.join(SHOT_DIR, 'mobile_390.png'), full_page=True)
    print('mobile:', Image.open(os.path.join(SHOT_DIR, 'mobile_390.png')).size)
    # 링크 4종 확인
    hrefs = pg.eval_on_selector_all('a.card', 'els => els.map(e => e.getAttribute("href"))')
    print('links:', len(hrefs))
    for h in hrefs:
        print('  ', h)
    pg.close()

    # 2) OG 썸네일 1200x630 합성용 렌더 (dsf=2 후 축소)
    pg2 = b.new_page(viewport={'width': 1200, 'height': 630}, device_scale_factor=2)
    pg2.goto('file://' + os.path.join(ROOT, '_dev', '_deals_preview', 'og_card.html'))
    pg2.wait_for_timeout(600)
    pg2.screenshot(path=os.path.join(SHOT_DIR, 'og_2x.png'))
    print('og raw:', Image.open(os.path.join(SHOT_DIR, 'og_2x.png')).size)
    b.close()

im = Image.open(os.path.join(SHOT_DIR, 'og_2x.png')).convert('RGB')
im = im.resize((1200, 630), Image.LANCZOS)
im.save(os.path.join(SHOT_DIR, 'deals_preview.jpg'), 'JPEG', quality=90, optimize=True, progressive=True)
print('preview:', im.size, os.path.getsize(os.path.join(SHOT_DIR, 'deals_preview.jpg')), 'bytes')
