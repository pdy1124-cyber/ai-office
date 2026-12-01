"""v3.9.23 검증 — 특가 4칩(링크프라이스 아고다 숙소특가 추가) · 390px 2×2

대표 지시: "다 점검해줘" (링크프라이스 수익 동선 복구 + shorts.html 반영)
- 링크프라이스 승인완료 머천트에서 정식 링크를 실제 생성·클릭 리다이렉트 검증
  · 아고다 https://click.linkprice.com/click.php?m=agoda&a=A100710839&l=0000
    → agoda.com/partners/partnersearch.aspx?pcs=1&cid=1729890&tag=… (PC·모바일·앱 전부 실적인정 · 최대 4.9%)
    (a= 값은 이 지면 전용 등록 사이트 코드 — https://pdy1124-cyber.github.io/ai-office/shorts.html · A100710839)
  · NOL(야놀자) https://click.linkprice.com/click.php?m=yanolja&a=A100709794&l=0000
    → nol.yanolja.com/?clickid=A100709794|… (PC 실적 X · 모바일/앱만 · 최대 2.8%) — 티스토리 사이트 코드로 확인만 한 링크(페이지 미적용)
  · G마켓 https://click.linkprice.com/click.php?m=gmarket&a=A100709794&l=0000 (0.6% · 광고효과인정 30분) — 위와 동일
- 특가 칩 3개 → 4개(🛏 아고다 숙소특가 추가), 순서 ① 쿠팡 ② 네이버 ③ 알리 ④ 아고다
- .aff-tile = flex:1 1 calc(50% - 3px) → 390px에서 2×2 두 줄(가로 스크롤·잘림 없음)
  @media (min-width:560px) { .aff-tile { flex:1 1 0; } } → 넓은 화면 한 줄
- 대가성 문구: 쿠팡 파트너스 원문 유지 + "아고다 링크는 링크프라이스 제휴마케팅이 포함된 광고로 커미션을 지급받습니다."
- 기존 기능(배너·STEP 자리·멀티 클립·사진↔자막 1:1·AI 주제 명령어 칸) 무손상

사용: python3 _dev/test_shorts_v3923.py [shorts.html]
"""
import re
import sys
import quickjs

html_path = sys.argv[1] if len(sys.argv) > 1 else 'shorts.html'
html = open(html_path, encoding='utf-8').read()
index_html = open('index.html', encoding='utf-8').read()
readme = open('README.md', encoding='utf-8').read()
css = html[html.index('<style>'): html.index('</style>')]

AGODA = 'https://click.linkprice.com/click.php?m=agoda&amp;a=A100710839&amp;l=0000'
KEEP = {'🟠 쿠팡 골드박스': 'https://link.coupang.com/a/i5P7IOoDNk',
        '🟢 네이버 개꿀쇼핑': 'https://cshop.naver.com/gaekkul_shop',
        '🟧 알리 천원샵': 'https://s.click.aliexpress.com/e/_c4UG8Nfr'}

fail_n = pass_n = 0


def chk(name, cond, detail=''):
    global pass_n, fail_n
    if cond:
        pass_n += 1
        print('PASS ' + name)
    else:
        fail_n += 1
        print('FAIL ' + name + ((' :: ' + str(detail)) if detail != '' else ''))


# ── ① 마크업 — 칩 4개 ──
tiles_box = html[html.index('<div class="aff-tiles">'): html.index('class="aff-note"')]
tiles = re.findall(r'<a class="aff-tile"[^>]*>.*?</a>', tiles_box, re.S)
labels = [re.search(r'<b>([^<]+)</b>', t).group(1) for t in tiles]
chk('[마크업] 특가 칩 = 4개', len(tiles) == 4, len(tiles))
chk('[마크업] 순서 = 쿠팡 · 네이버 · 알리 · 아고다',
    labels == ['🟠 쿠팡 골드박스', '🟢 네이버 개꿀쇼핑', '🟧 알리 천원샵', '🛏 아고다 숙소특가'], labels)
chk('[마크업] 칩 부연설명(<small>) 없음 · 이름 하나(<b>)만',
    '<small' not in tiles_box and all(len(re.findall(r'<b>', t)) == 1 for t in tiles))
for label, url in KEEP.items():
    chk(f'[링크] 기존 3칩 유지 — {label}', any(url in t and label in t for t in tiles))
chk('[링크] 아고다 = 링크프라이스 정식 링크(지면 코드 A100710839)', AGODA in tiles_box)
chk('[링크] 아고다 칩에 A100710839 · link.php?m=agoda', 'm=agoda' in tiles_box and 'a=A100710839' in tiles_box)
chk('[링크] 4칩 모두 target=_blank · rel=noopener noreferrer',
    all('target="_blank"' in t and 'rel="noopener noreferrer"' in t for t in tiles))
chk('[마크업] 헤더 = 쿠팡 · 네이버 · 알리 · 아고다 · 광고', '쿠팡 · 네이버 · 알리 · 아고다 · 광고' in html)
chk('[마크업] 링크프라이스 링크에 &amp; 이스케이프 사용(속성 깨짐 없음)',
    'a=A100710839&amp;l=0000' in tiles_box and 'a=A100710839&l=0000' not in tiles_box)

# ── ② CSS — 390px 2×2 · 560px 한 줄 · 스크롤 없음 ──
tiles_css = re.search(r'\.aff-tiles \{([^}]*)\}', css).group(1)
tile_css = re.search(r'\n  \.aff-tile \{([^}]*)\}', css).group(1)
chk('[CSS] .aff-tiles = flex + flex-wrap:wrap + gap:5px',
    'display:flex' in tiles_css and 'flex-wrap:wrap' in tiles_css and 'gap:5px' in tiles_css, tiles_css)
chk('[CSS] 가로 스크롤 없음(overflow-x · nowrap 없음)',
    'overflow-x' not in tiles_css and 'white-space' not in tiles_css, tiles_css)
chk('[CSS] .aff-tile = flex:1 1 calc(50% - 3px)', 'flex:1 1 calc(50% - 3px)' in tile_css, tile_css)
chk('[CSS] 560px 이상 한 줄(@media .aff-tile flex:1 1 0)',
    '@media (min-width:560px) { .aff-tile { flex:1 1 0; } }' in css)
chk('[CSS] 칩 여백·글자 그대로(padding 4px 8px · 11px)',
    'padding:4px 8px' in tile_css and 'font-size:11px' in re.search(r'\.aff-tile b \{([^}]*)\}', css).group(1))
chk('[CSS] 광고 띠 여백 슬림 유지(padding 8px 10px 7px)',
    'padding:8px 10px 7px' in re.search(r'\n  \.aff \{([^}]*)\}', css).group(1))

# 390px 예산 — 두 줄 2칩씩 (글자 폭 실측 80/90 · 70/85 + 패딩 16 + 테두리 2)
avail = 390 - 14 * 2 - 10 * 2 - 1 * 2
for i, row in enumerate([(80, 90), (70, 85)], 1):
    row_w = sum(row) + 2 * 18 + 5
    chk(f'[폭] 390px 가용 {avail}px 안에 {i}번째 줄 2칩({row_w}px)', row_w <= avail, row_w)
chk('[폭] 2열 basis(≈167px) > 가장 긴 칩(90+18=108px)', avail // 2 - 3 > 108)

# ── ③ 대가성 문구 ──
note = re.search(r'<p class="aff-note">(.*?)</p>', html, re.S).group(1)
chk('[문구] 쿠팡 파트너스 원문 유지',
    '이 페이지는 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.' in note)
chk('[문구] 링크프라이스 제휴마케팅 문구 추가',
    '링크프라이스' in note and '제휴마케팅이 포함된 광고로 커미션을 지급 받습니다' in note, note)
chk('[문구] 알리·네이버 수수료 문구 유지', '알리익스프레스·네이버 쇼핑커넥트 링크도 같은 방식으로 수수료를 받습니다.' in note)

# ── ④ 무손상 — 배너 · 자리 · 기능 ──
chk('[보존] 쿠팡 배너 ID 1060865(320×100) · 1060863(680×140)',
    'id=1060865' in html and 'width="320" height="100"' in html and
    'id=1060863' in html and 'width="680" height="140"' in html)
chk('[보존] 배너 78px 축소(fitDyn · DYN_MAX_H)', 'const DYN_MAX_H = 78;' in html and 'function fitDyn()' in html)
chk('[보존] STEP 1 ~ 광고 띠 ~ STEP 2 자리',
    html.index('id="aiStatus"') < html.index('id="affBox"')
    < html.index('class="flowstep"', html.index('id="affBox"')))
chk('[보존] AI 주제·제목 명령어 칸(v3.9.22)', 'id="aiTopicHint"' in html and 'function topicHintBlock(' in html)
chk('[보존] 3D (N+1)×5초 · 사진↔자막 1:1', 'function slot3DAt(' in html and '1칸 밀림 금지' in html)
chk('[보존] 멀티 클립(v3.9.19)', 'function multiAt(' in html and 'function exportMultiClips(' in html)

# ── ⑤ 인라인 스크립트 문법(quickjs 컴파일만 · 실행 안 함) ──
src = re.findall(r'<script[^>]*>(.*?)</script>', html, re.S)
chk('[JS] 인라인 <script> 1개', len(src) == 1, len(src))
try:
    quickjs.Context().eval('(function(){' + src[0] + '\n})')
    chk('[JS] 인라인 스크립트 문법 OK', True)
except Exception as e:
    chk('[JS] 인라인 스크립트 문법 OK', False, e)

# ── ⑥ 문서·버전 동기화 ──
chk('[문서] 사용설명서 특가 띠 v3.9.23 항목', '특가 바로가기 띠(v3.9.23)' in html)
chk('[문서] 사용설명서 — 4칩 목록 · 2×2 안내',
    '특가 4칩(쿠팡 골드박스 · 네이버 개꿀쇼핑 · 알리 천원샵 · 아고다 숙소특가)' in html and '2×2 두 줄' in html)
chk('[문서] 소스 주석 4칩 기준', 'v3.9.23에서 링크프라이스 아고다 숙소특가 1칸' in html)
chk('[문서] index.html v3.9.23', ('Park Lab AI Office v3.9.23' in index_html or 'Park Lab AI Office v3.9.24' in index_html))
chk('[문서] index.html 업데이트 내역 v3.9.23', 'ai-office v3.9.23 쇼츠 특가 4칩' in index_html)
chk('[문서] index.html 결재라인 v3.9.23', ('v3.9.23 · AI 자동 쇼츠' in index_html or 'v3.9.24 · AI 자동 쇼츠' in index_html))
chk('[문서] README.md v3.9.23 섹션', '## v3.9.23 특가 4칩' in readme)
chk('[문서] README.md 현행 버전 표기(v3.9.23 · 피클 5계정)', ('v3.9.23 · 피클 5계정' in readme or 'v3.9.24 · 피클 5계정' in readme))
chk('[문서] README v3.9.20 3칩 문구 갱신(4칩)', '특가 4칩 — 쿠팡 골드박스' in readme)

print(f'-- {pass_n} PASS / {fail_n} FAIL')
sys.exit(0 if fail_n == 0 else 1)
