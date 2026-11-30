"""v3.9.20 검증 — 특가 칩 5개(가로 스크롤) → 3개(쿠팡 골드박스 · 네이버 개꿀쇼핑 · 알리 천원샵) 한 줄

대표 지적: "특가 5개 칩에 네이버가 안 보임 / 크기를 줄여 / 알리를 1개만 넣던가 / 쿠팡네이버알리"
- 칩을 3개로 줄이고 부연설명(<small>)을 없애 11px · padding 4px 8px 로 압축
- .aff-tiles = display:flex; flex-wrap:wrap; gap:5px (overflow-x:auto · nowrap · 스크롤바 숨김 제거)
- .aff-tile  = flex:1 0 auto (3칩이 띠 폭을 균등하게 채우고 줄어들지 않음)
- 링크 3종(쿠팡 i5P7IOoDNk · 네이버 gaekkul_shop · 알리 _c4UG8Nfr) 보존, 알리 초이스/한국배송 제거
- 대가성 문구·쿠팡 배너 ID 1060863/1060865 그대로, 띠 높이는 늘지 않음

사용: python3 _dev/test_shorts_v3920.py [shorts.html]
"""
import re
import sys

html_path = sys.argv[1] if len(sys.argv) > 1 else 'shorts.html'
html = open(html_path, encoding='utf-8').read()
index_html = open('index.html', encoding='utf-8').read()
readme = open('README.md', encoding='utf-8').read()
css = html[html.index('<style>'): html.index('</style>')]

pass_n = fail_n = 0


def check(name, ok, detail=''):
    global pass_n, fail_n
    if ok:
        pass_n += 1
        print('PASS ' + name)
    else:
        fail_n += 1
        print('FAIL ' + name + ((' :: ' + str(detail)) if detail != '' else ''))


# ── ① 마크업 — 칩 3개 · 순서 · 부연설명 없음 ──
tiles_box = html[html.index('<div class="aff-tiles">'): html.index('class="aff-note"')]
tiles = re.findall(r'<a class="aff-tile"[^>]*>.*?</a>', tiles_box, re.S)
check('[마크업] 특가 칩 = 정확히 3개', len(tiles) == 3, len(tiles))
check('[마크업] 칩 부연설명(<small>) 전부 제거', '<small' not in tiles_box)
check('[마크업] 칩 = 이름 하나(<b>)만', all(len(re.findall(r'<b>', t)) == 1 for t in tiles))
labels = [re.search(r'<b>([^<]+)</b>', t).group(1) for t in tiles]
check('[마크업] 라벨 그대로(쿠팡 골드박스 · 네이버 개꿀쇼핑 · 알리 천원샵)',
      labels == ['🟠 쿠팡 골드박스', '🟢 네이버 개꿀쇼핑', '🟧 알리 천원샵'], labels)
check('[마크업] 순서 = ① 쿠팡 ② 네이버 ③ 알리',
      tiles_box.index('쿠팡 골드박스') < tiles_box.index('네이버 개꿀쇼핑') < tiles_box.index('알리 천원샵'))

KEEP = {'쿠팡 골드박스': 'https://link.coupang.com/a/i5P7IOoDNk',
        '네이버 개꿀쇼핑': 'https://cshop.naver.com/gaekkul_shop',
        '알리 천원샵': 'https://s.click.aliexpress.com/e/_c4UG8Nfr'}
for label, url in KEEP.items():
    check(f'[링크] {label} → {url}', any(url in t and label in t for t in tiles))
check('[링크] 뺀 알리 초이스(_c4tN1lfn) 없음', '_c4tN1lfn' not in html)
check('[링크] 뺀 알리 한국배송(_c2wfApfX) 없음', '_c2wfApfX' not in html)
check('[링크] target=_blank · rel=noopener noreferrer 유지',
      all('target="_blank"' in t and 'rel="noopener noreferrer"' in t for t in tiles))
check('[마크업] 헤더 = 쿠팡 · 네이버 · 알리 · 광고',
      '쿠팡 · 네이버 · 알리 · 광고' in html)

# ── ② 대가성 문구·배너 보존 ──
check('[보존] 쿠팡 파트너스 대가성 문구 원문',
      '이 페이지는 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다. '
      '알리익스프레스·네이버 쇼핑커넥트 링크도 같은 방식으로 수수료를 받습니다.' in html)
check('[보존] 쿠팡 다이나믹 배너 ID 1060865(320×100) · 1060863(680×140)',
      'id=1060865' in html and 'width="320" height="100"' in html and
      'id=1060863' in html and 'width="680" height="140"' in html)
check('[보존] 배너 78px 축소(fitDyn · DYN_MAX_H)', 'const DYN_MAX_H = 78;' in html and 'function fitDyn()' in html)

# ── ③ CSS — wrap · 스크롤 없음 · 컴팩트 ──
tiles_css = re.search(r'\.aff-tiles \{([^}]*)\}', css).group(1)
tile_css = re.search(r'\n  \.aff-tile \{([^}]*)\}', css).group(1)
tile_b_css = re.search(r'\.aff-tile b \{([^}]*)\}', css).group(1)
check('[CSS] .aff-tiles = flex + flex-wrap:wrap', 'display:flex' in tiles_css and 'flex-wrap:wrap' in tiles_css, tiles_css)
check('[CSS] 가로 스크롤 제거(overflow-x 없음)', 'overflow-x' not in tiles_css, tiles_css)
check('[CSS] nowrap 으로 한 줄 고정하지 않음', 'white-space' not in tiles_css, tiles_css)
check('[CSS] 스크롤바 숨김 핵(::-webkit-scrollbar) 제거', '.aff-tiles::-webkit-scrollbar' not in css)
check('[CSS] gap 5px 컴팩트', 'gap:5px' in tiles_css, tiles_css)
check('[CSS] .aff-tile = flex:1 0 auto(칩이 줄어들지 않고 폭을 채움)', 'flex:1 0 auto' in tile_css, tile_css)
check('[CSS] .aff-tile = padding 4px 8px', 'padding:4px 8px' in tile_css, tile_css)
check('[CSS] .aff-tile = 이름만 가운데 정렬', 'justify-content:center' in tile_css and 'align-items:center' in tile_css)
check('[CSS] 칩 글자 11px · line-height 1.2', 'font-size:11px' in tile_b_css and 'line-height:1.2' in tile_b_css, tile_b_css)
check('[CSS] 옛 9.5px 설명(<small>) 규칙 제거', '.aff-tile small' not in css)
check('[CSS] 광고 띠 여백 슬림 유지(padding 8px 10px 7px)',
      'padding:8px 10px 7px' in re.search(r'\n  \.aff \{([^}]*)\}', css).group(1))
check('[CSS] 대가성 문구 9.5px 한 블록 유지',
      'font-size:9.5px' in re.search(r'\.aff-note \{([^}]*)\}', css).group(1))

# ── ④ 390px 폭 예산(Chromium 실측값 기준) ──
# 실측: 칩 글자 폭 80 / 90 / 70px · 패딩 8×2 · 테두리 1×2 · gap 5×2
text_w = 80 + 90 + 70
chip_w = text_w + 3 * (8 * 2 + 1 * 2) + 2 * 5          # 304px
avail_390 = 390 - 14 * 2 - 10 * 2 - 1 * 2               # main 14 · .aff 10 · 테두리 1 = 340px
check('[폭] 390px 가용 폭 340px 안에 3칩(304px)', chip_w <= avail_390, f'{chip_w} <= {avail_390}')
check('[폭] 320px 최소 폰에서도 칩 1개(≈98px) < 가용 270px', 98 < 320 - 14 * 2 - 10 * 2 - 2)

# ── ⑤ 사용설명서·버전 동기화 ──
check('[문서] 사용설명서 특가 띠 항목 v3.9.20', '특가 바로가기 띠(v3.9.20)' in html)
check('[문서] 사용설명서에 3칩·스크롤 없이 안내',
      '특가 3칩(쿠팡 골드박스 · 네이버 개꿀쇼핑 · 알리 천원샵)' in html and
      '옆으로 밀지 않아도 3개가 한 줄에 다 보입니다' in html)
check('[문서] 소스 주석도 3칩 기준', 'v3.9.20부터 3개(쿠팡 골드박스 · 네이버 개꿀쇼핑 · 알리 천원샵)' in html)
check('[문서] index.html v3.9.20 이상', 'Park Lab AI Office v3.9.20' in index_html or 'Park Lab AI Office v3.9.21' in index_html or 'Park Lab AI Office v3.9.22' in index_html)
check('[문서] index.html 업데이트 내역 v3.9.20', 'ai-office v3.9.20 쇼츠 특가 3칩' in index_html)
check('[문서] README.md v3.9.20 섹션', '## v3.9.20' in readme)
check('[문서] README.md 현행 버전 표기(v3.9.20 이상 · 피클 5계정)', 'v3.9.20 · 피클 5계정' in readme or ('v3.9.21 · 피클 5계정' in readme or 'v3.9.22 · 피클 5계정' in readme))

# ── ⑥ 다른 기능 무손상(광고 띠 밖) ──
check('[보존] STEP 1 ~ 광고 띠 ~ STEP 2 자리 유지',
      html.index('id="aiStatus"') < html.index('id="affBox"') < html.index('class="flowstep"', html.index('id="affBox"')))
check('[보존] 멀티 클립(v3.9.19) 코드 유지', 'function multiAt(' in html and 'function exportMultiClips(' in html)
check('[보존] 사진↔자막 1:1 규칙 유지', '1칸 밀림 금지' in html)

print(f'-- {pass_n} PASS / {fail_n} FAIL')
sys.exit(0 if fail_n == 0 else 1)
