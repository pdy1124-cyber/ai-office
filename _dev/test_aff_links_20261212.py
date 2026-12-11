"""2026-12-12 검증 — 알리 제휴 링크 404 교체(새 링크 2건 연결)

배경: 기존 `s.click.aliexpress.com/e/_c4UG8Nfr` 가 404(`www.aliexpress.com/s/error/404`)로
떨어져 12-11 04:25 에 카드를 ‘준비 중’(비활성)으로 막아 두었다. 새 링크 2건이
`portals.aliexpress.com` 기준 HTTP 200(`aff_platform=portals-tool`)으로 확인되어
deals.html · links.html 카드 4곳과 shorts.html 특가 칩 2곳에 연결했다.

① 옛 링크(_c4UG8Nfr)는 화면 3장에서 0건 (변경 이력 안의 과거 기록은 제외)
② 새 링크 2건이 각각 있어야 할 자리에 있다
   - _c3wxouvL(한국몰·KRW 권장): deals.html 카드 · links.html 카드 · shorts.html 칩 2곳
   - _c4Ks6Is1(특가 모음): deals.html 카드 · links.html 카드
③ 제휴 링크는 rel="noopener sponsored" + 대가성 고지 문구 유지
④ ‘천원샵 · 준비 중’ 잔존 0 (라벨은 ‘알리 특가’로 정리)
⑤ shorts.html 특가 칩은 여전히 4개 · 390px 2×2 배치 규격(flex-wrap) 유지

사용: python3 _dev/test_aff_links_20261212.py
"""
import re
import sys

OLD = 'https://s.click.aliexpress.com/e/_c4UG8Nfr'
NEW_HOME = 'https://s.click.aliexpress.com/e/_c3wxouvL'
NEW_BEST = 'https://s.click.aliexpress.com/e/_c4Ks6Is1'

fails = []


def chk(name, ok, detail=''):
    print(('PASS  ' if ok else 'FAIL  ') + name + ('' if ok else f'  → {detail}'))
    if not ok:
        fails.append(name)


deals = open('deals.html', encoding='utf-8').read()
links = open('links.html', encoding='utf-8').read()
shorts = open('shorts.html', encoding='utf-8').read()

# ① 옛 링크 0건 — index.html 은 변경 이력에 과거 사실로 남기므로 대상에서 뺀다
for name, body in (('deals.html', deals), ('links.html', links), ('shorts.html', shorts)):
    chk(f'[옛 링크] {name} 에 _c4UG8Nfr 없음', '_c4UG8Nfr' not in body,
        body.count('_c4UG8Nfr'))

# ② 새 링크
chk('[새 링크] deals.html 한국몰 링크 1개', deals.count(NEW_HOME) == 1, deals.count(NEW_HOME))
chk('[새 링크] deals.html 특가모음 링크 1개', deals.count(NEW_BEST) == 1, deals.count(NEW_BEST))
chk('[새 링크] links.html 한국몰 링크 1개', links.count(NEW_HOME) == 1, links.count(NEW_HOME))
chk('[새 링크] links.html 특가모음 링크 1개', links.count(NEW_BEST) == 1, links.count(NEW_BEST))
chk('[새 링크] shorts.html 한국몰 링크 2개(특가 띠 2곳)', shorts.count(NEW_HOME) == 2,
    shorts.count(NEW_HOME))
chk('[새 링크] shorts.html 특가모음 미사용(칩은 1개 링크로 유지)', NEW_BEST not in shorts)

# ③ 제휴 표기 — sponsored rel + 고지
for name, body in (('deals.html', deals), ('links.html', links)):
    chk(f'[제휴 표기] {name} 알리 카드 rel="noopener sponsored"',
        f'href="{NEW_HOME}" target="_blank" rel="noopener sponsored"' in body and
        f'href="{NEW_BEST}" target="_blank" rel="noopener sponsored"' in body)
    chk(f'[제휴 표기] {name} 제휴 고지 문구 유지',
        '제휴(어필리에이트) 링크이며' in body or '제휴(어필리에이트) 링크' in body)
chk('[제휴 표기] shorts.html 알리 칩 rel="noopener noreferrer"',
    f'href="{NEW_HOME}" target="_blank" rel="noopener noreferrer"' in shorts)

# ④ 라벨 — 천원샵/준비 중 잔존 0, ‘알리 특가’ 표기
for name, body in (('deals.html', deals), ('links.html', links), ('shorts.html', shorts)):
    chk(f'[라벨] {name} 천원샵 잔존 0', '천원샵' not in body, body.count('천원샵'))
    chk(f'[라벨] {name} 알리 특가 표기 있음', '알리 특가' in body)
    chk(f'[라벨] {name} 비활성 알리 카드/칩 없음',
        '알리 천원샵 <span class="soon">' not in body and '알리 천원샵 · 준비 중' not in body)

# ⑤ shorts.html 특가 칩 개수·배치 규격
tiles = re.findall(r'<a class="aff-tile"[^>]*>', shorts)
chk('[칩] shorts.html 특가 칩 4개 × 2번 띠 = 8개', len(tiles) == 8, len(tiles))
chk('[칩] shorts.html 비활성 칩(is-off) 0개', 'aff-tile is-off' not in shorts)
chk('[칩] shorts.html 쿠팡·네이버·아고다 링크 그대로',
    'https://link.coupang.com/a/i5P7IOoDNk' in shorts and
    'https://cshop.naver.com/gekkul_shop' not in shorts and
    shorts.count('https://cshop.naver.com/gaekkul_shop') == 2 and
    'a=A100710839&amp;l=0000' in shorts)
chk('[칩] shorts.html 390px 2×2 배치 규격(flex-wrap:wrap)',
    bool(re.search(r'\.aff-tiles\s*\{[^}]*flex-wrap\s*:\s*wrap', shorts)))

# ⑥ links.html 제휴 개수 표기
chk('[표기] links.html 제휴 5종 표기', '제휴 포함 · 5종 + 토스쇼핑 4종' in links)
chk('[표기] deals.html 섹션 부제 알리 특가 2종', '최저가 허브 · 알리 특가 2종 · 여행 숙소특가' in deals)

print()
if fails:
    print(f'FAIL {len(fails)}건: ' + ' / '.join(fails))
    sys.exit(1)
print('ALL PASS')
